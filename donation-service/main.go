// donation-service registra as doações e publica o evento DonationCreated no SQS.
//
// Uso:
//
//	donation-service              inicia a API HTTP e o worker do outbox
//	donation-service migrate      aplica as migrações do banco e sai
//	donation-service healthcheck  consulta /health/ready (a imagem distroless não tem curl)
package main

import (
	"context"
	"database/sql"
	"database/sql/driver"
	"errors"
	"fmt"
	"log/slog"
	"net/http"
	"os"
	"os/signal"
	"strconv"
	"strings"
	"sync"
	"syscall"
	"time"

	"github.com/XSAM/otelsql"
	_ "github.com/jackc/pgx/v5/stdlib"
	"github.com/joho/godotenv"
	semconv "go.opentelemetry.io/otel/semconv/v1.40.0"
	"go.opentelemetry.io/otel/trace"
)

func main() {
	if len(os.Args) > 1 && os.Args[1] == "healthcheck" {
		os.Exit(healthcheck())
	}
	_ = godotenv.Load() // .env só existe no ambiente local

	cfg, err := LoadConfig()
	if err != nil {
		newLogger(cfg.LogLevel, nil).Error("configuração inválida", "error", err)
		os.Exit(1)
	}

	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()

	cmd := "serve"
	if len(os.Args) > 1 {
		cmd = os.Args[1]
	}

	switch cmd {
	case "serve":
		tel, terr := setupTelemetry(ctx)
		if terr != nil {
			newLogger(cfg.LogLevel, nil).Error("falha ao iniciar a telemetria", "error", terr)
			os.Exit(1)
		}
		log := newLogger(cfg.LogLevel, tel)
		err = serve(ctx, cfg, log)
		flushCtx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
		if ferr := tel.Shutdown(flushCtx); ferr != nil {
			log.Warn("falha ao enviar a telemetria pendente", "error", ferr)
		}
		cancel()
		if err != nil {
			log.Error("encerrando com erro", "error", err)
			os.Exit(1)
		}
		return
	case "migrate":
		err = migrate(ctx, cfg, newLogger(cfg.LogLevel, nil))
	default:
		err = fmt.Errorf("comando desconhecido %q (use: serve | migrate | healthcheck)", cmd)
	}
	if err != nil {
		newLogger(cfg.LogLevel, nil).Error("encerrando com erro", "error", err)
		os.Exit(1)
	}
}

func migrate(ctx context.Context, cfg Config, log *slog.Logger) error {
	db, err := openDB(ctx, cfg, log)
	if err != nil {
		return err
	}
	defer db.Close()
	if err := RunMigrations(ctx, db, log); err != nil {
		return err
	}
	log.Info("migrações concluídas")
	return nil
}

func serve(ctx context.Context, cfg Config, log *slog.Logger) error {
	db, err := openDB(ctx, cfg, log)
	if err != nil {
		return err
	}
	defer db.Close()

	if strings.EqualFold(os.Getenv("MIGRATE_ON_START"), "true") {
		if err := RunMigrations(ctx, db, log); err != nil {
			return err
		}
	}

	store := NewPostgresStore(db)
	if _, err := otelsql.RegisterDBStatsMetrics(db, otelsql.WithAttributes(semconv.DBSystemNamePostgreSQL)); err != nil {
		log.Warn("métricas do pool de conexões indisponíveis", "error", err)
	}
	if err := registerOutboxGauge(store); err != nil {
		log.Warn("métrica outbox.pending indisponível", "error", err)
	}

	var publisher Publisher = LogPublisher{log: log}
	if cfg.SQSEnabled() {
		p, err := NewSQSPublisher(ctx, cfg.AWSRegion, cfg.SQSURL)
		if err != nil {
			return err
		}
		publisher = p
		log.Info("integração com AWS SQS ativada", "queue_url", cfg.SQSURL)
	} else {
		log.Warn("AWS_SQS_URL não definida: eventos serão apenas registrados em log")
	}

	workerCtx, stopWorker := context.WithCancel(context.WithoutCancel(ctx))
	var wg sync.WaitGroup
	wg.Add(1)
	go func() {
		defer wg.Done()
		NewOutboxWorker(store, publisher, log, cfg.OutboxPollInterval, cfg.OutboxBatchSize).Run(workerCtx)
	}()

	app := NewApp(store, log)
	srv := &http.Server{
		Addr:              ":" + cfg.Port,
		Handler:           app.Handler(),
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       10 * time.Second,
		WriteTimeout:      15 * time.Second,
		IdleTimeout:       60 * time.Second,
	}

	srvErr := make(chan error, 1)
	go func() {
		log.Info("donation-service rodando", "port", cfg.Port)
		if err := srv.ListenAndServe(); err != nil && !errors.Is(err, http.ErrServerClosed) {
			srvErr <- err
		}
		close(srvErr)
	}()

	select {
	case err := <-srvErr:
		stopWorker()
		wg.Wait()
		return err
	case <-ctx.Done():
	}

	// readiness vai a 503, as requisições em andamento terminam e o worker fecha o lote atual
	log.Info("sinal de término recebido; iniciando graceful shutdown")
	app.shuttingDown.Store(true)

	shutdownCtx, cancel := context.WithTimeout(context.Background(), cfg.ShutdownTimeout)
	defer cancel()
	if err := srv.Shutdown(shutdownCtx); err != nil {
		log.Error("erro no shutdown do servidor HTTP", "error", err)
	}
	stopWorker()
	wg.Wait()
	log.Info("donation-service finalizado")
	return nil
}

// openDB tenta conectar com backoff até DBConnectTimeout, para o pod não reiniciar
// em loop enquanto o banco ainda está subindo.
func openDB(ctx context.Context, cfg Config, log *slog.Logger) (*sql.DB, error) {
	db, err := otelsql.Open("pgx", cfg.DatabaseURL,
		otelsql.WithAttributes(semconv.DBSystemNamePostgreSQL),
		otelsql.WithSpanOptions(otelsql.SpanOptions{
			OmitConnResetSession: true,
			OmitConnPrepare:      true,
			OmitRows:             true,
			// sem um span pai (polling do worker, ping do readiness) a consulta não vira trace
			SpanFilter: func(ctx context.Context, _ otelsql.Method, _ string, _ []driver.NamedValue) bool {
				return trace.SpanContextFromContext(ctx).IsValid()
			},
		}))
	if err != nil {
		return nil, fmt.Errorf("configuração do banco inválida: %w", err)
	}
	db.SetMaxOpenConns(cfg.DBMaxOpenConns)
	db.SetMaxIdleConns(cfg.DBMaxIdleConns)
	db.SetConnMaxLifetime(cfg.DBConnMaxLifetime)

	deadline := time.Now().Add(cfg.DBConnectTimeout)
	delay := 500 * time.Millisecond
	for attempt := 1; ; attempt++ {
		pingCtx, cancel := context.WithTimeout(ctx, 3*time.Second)
		err = db.PingContext(pingCtx)
		cancel()
		if err == nil {
			log.Info("conectado ao PostgreSQL", "attempt", attempt)
			return db, nil
		}
		if time.Now().After(deadline) || ctx.Err() != nil {
			_ = db.Close()
			return nil, fmt.Errorf("banco indisponível após %d tentativas: %w", attempt, err)
		}
		log.Warn("banco indisponível; nova tentativa", "attempt", attempt, "retry_in", delay.String(), "error", err)
		select {
		case <-time.After(delay):
		case <-ctx.Done():
		}
		delay = min(delay*2, 5*time.Second)
	}
}

func healthcheck() int {
	port := os.Getenv("PORT")
	if port == "" {
		port = "8082"
	}
	if _, err := strconv.Atoi(port); err != nil {
		fmt.Fprintln(os.Stderr, "PORT inválida:", port)
		return 1
	}
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer cancel()
	// o destino é sempre 127.0.0.1; só a porta vem do ambiente, já validada acima
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, "http://127.0.0.1:"+port+"/health/ready", nil) // #nosec G704
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		return 1
	}
	resp, err := http.DefaultClient.Do(req) // #nosec G704
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		return 1
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		fmt.Fprintln(os.Stderr, "status", resp.StatusCode)
		return 1
	}
	return 0
}
