package main

import (
	"context"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"net/http"
	"strconv"
	"strings"
	"sync/atomic"
	"time"

	"go.opentelemetry.io/contrib/instrumentation/net/http/otelhttp"
)

const (
	defaultPageSize = 50
	maxPageSize     = 100
	maxBodyBytes    = 64 << 10
	readyTimeout    = 2 * time.Second
)

type App struct {
	store Store
	log   *slog.Logger
	// no shutdown o readiness passa a 503 para o pod sair do Service antes de fechar
	shuttingDown atomic.Bool
	metrics      businessMetrics
}

func NewApp(store Store, log *slog.Logger) *App {
	return &App{store: store, log: log, metrics: newBusinessMetrics()}
}

// Handler é o Routes com o span SERVER e as métricas HTTP do OpenTelemetry. As probes ficam de fora.
func (a *App) Handler() http.Handler {
	// o otelhttp lê a rota do ServeMux (r.Pattern) para o nome do span e o atributo http.route
	return otelhttp.NewHandler(a.Routes(), serviceName,
		otelhttp.WithFilter(func(r *http.Request) bool { return !strings.HasPrefix(r.URL.Path, "/health") }))
}

func (a *App) Routes() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /health", a.liveness) // compatibilidade com a versão original
	mux.HandleFunc("GET /health/live", a.liveness)
	mux.HandleFunc("GET /health/ready", a.readiness)
	mux.HandleFunc("POST /donations", a.createDonation)
	mux.HandleFunc("GET /donations", a.listDonations)
	mux.HandleFunc("/donations", methodNotAllowed("GET, POST"))
	mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		writeError(w, http.StatusNotFound, "Recurso não encontrado")
	})
	return a.recoverer(a.requestLogger(mux))
}

func (a *App) liveness(w http.ResponseWriter, _ *http.Request) {
	writeJSON(w, http.StatusOK, map[string]string{"status": "ok", "service": "donation-service"})
}

func (a *App) readiness(w http.ResponseWriter, r *http.Request) {
	if a.shuttingDown.Load() {
		writeJSON(w, http.StatusServiceUnavailable, map[string]string{"status": "shutting_down", "service": "donation-service"})
		return
	}
	ctx, cancel := context.WithTimeout(r.Context(), readyTimeout)
	defer cancel()
	if err := a.store.Ping(ctx); err != nil {
		a.log.Warn("readiness: banco indisponível", "error", err)
		writeJSON(w, http.StatusServiceUnavailable, map[string]any{
			"status": "unavailable", "service": "donation-service",
			"checks": map[string]string{"database": "down"},
		})
		return
	}
	writeJSON(w, http.StatusOK, map[string]any{
		"status": "ok", "service": "donation-service",
		"checks": map[string]string{"database": "up"},
	})
}

func (a *App) createDonation(w http.ResponseWriter, r *http.Request) {
	r.Body = http.MaxBytesReader(w, r.Body, maxBodyBytes)
	var in DonationInput
	dec := json.NewDecoder(r.Body)
	if err := dec.Decode(&in); err != nil {
		writeError(w, http.StatusBadRequest, "Payload inválido")
		return
	}
	if err := dec.Decode(&struct{}{}); !errors.Is(err, io.EOF) {
		writeError(w, http.StatusBadRequest, "Payload inválido: esperado um único objeto JSON")
		return
	}
	if fieldErrs := in.Validate(); fieldErrs != nil {
		writeJSON(w, http.StatusBadRequest, map[string]any{"error": "Dados inválidos", "fields": fieldErrs})
		return
	}

	key := r.Header.Get("Idempotency-Key")
	if key != "" && !validIdempotencyKey(key) {
		writeError(w, http.StatusBadRequest, "Idempotency-Key inválida (1 a 128 caracteres ASCII visíveis)")
		return
	}

	// não há gateway de pagamento: toda doação é aprovada, como no código original
	d, created, err := a.store.CreateDonation(r.Context(), in, StatusApproved, key)
	if err != nil {
		a.log.ErrorContext(r.Context(), "erro ao salvar doação", "error", err)
		writeError(w, http.StatusInternalServerError, "Erro interno")
		return
	}
	if !created {
		if !in.SameAs(d) {
			writeError(w, http.StatusConflict, "Idempotency-Key já utilizada com outro payload")
			return
		}
		w.Header().Set("Idempotent-Replayed", "true")
		writeJSON(w, http.StatusOK, d)
		return
	}

	a.metrics.donationsCreated.Add(r.Context(), 1)
	a.metrics.donationsAmount.Add(r.Context(), d.Amount)
	a.log.InfoContext(r.Context(), "doação registrada", "donation_id", d.ID, "ngo_id", d.NgoID, "amount", d.Amount)
	writeJSON(w, http.StatusCreated, d)
}

func (a *App) listDonations(w http.ResponseWriter, r *http.Request) {
	q := r.URL.Query()
	limit, err := parseIntParam(q.Get("limit"), defaultPageSize, 1, maxPageSize)
	if err != nil {
		writeError(w, http.StatusBadRequest, "limit deve ser um inteiro entre 1 e 100")
		return
	}
	beforeID, err := parseIntParam(q.Get("before_id"), 0, 1, int(^uint32(0)>>1))
	if err != nil {
		writeError(w, http.StatusBadRequest, "before_id deve ser um inteiro positivo")
		return
	}

	donations, err := a.store.ListDonations(r.Context(), limit, beforeID)
	if err != nil {
		a.log.ErrorContext(r.Context(), "erro ao listar doações", "error", err)
		writeError(w, http.StatusInternalServerError, "Erro interno")
		return
	}
	// o corpo continua sendo uma lista; o cursor vai no header
	if len(donations) == limit {
		w.Header().Set("X-Next-Before-Id", strconv.Itoa(donations[len(donations)-1].ID))
	}
	writeJSON(w, http.StatusOK, donations)
}

func parseIntParam(raw string, def, min, max int) (int, error) {
	if raw == "" {
		return def, nil
	}
	n, err := strconv.Atoi(raw)
	if err != nil || n < min || n > max {
		return 0, errors.New("fora do intervalo")
	}
	return n, nil
}

func methodNotAllowed(allow string) http.HandlerFunc {
	return func(w http.ResponseWriter, _ *http.Request) {
		w.Header().Set("Allow", allow)
		writeError(w, http.StatusMethodNotAllowed, "Método não permitido")
	}
}

func writeJSON(w http.ResponseWriter, status int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(v)
}

func writeError(w http.ResponseWriter, status int, msg string) {
	writeJSON(w, status, map[string]string{"error": msg})
}

type statusRecorder struct {
	http.ResponseWriter
	status int
}

func (s *statusRecorder) WriteHeader(code int) {
	s.status = code
	s.ResponseWriter.WriteHeader(code)
}

func (a *App) requestLogger(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		start := time.Now()
		rec := &statusRecorder{ResponseWriter: w, status: http.StatusOK}
		next.ServeHTTP(rec, r)
		if r.URL.Path == "/health" || r.URL.Path == "/health/live" || r.URL.Path == "/health/ready" {
			return // probes não entram no log
		}
		level := slog.LevelInfo
		if rec.status >= 500 {
			level = slog.LevelError
		}
		a.log.Log(r.Context(), level, "request",
			"method", r.Method, "path", r.URL.Path, "status", rec.status,
			"duration_ms", float64(time.Since(start).Microseconds())/1000)
	})
}

func (a *App) recoverer(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		defer func() {
			if rv := recover(); rv != nil {
				if rv == http.ErrAbortHandler {
					panic(rv)
				}
				a.log.ErrorContext(r.Context(), "panic na requisição", "panic", rv, "path", r.URL.Path)
				writeError(w, http.StatusInternalServerError, "Erro interno")
			}
		}()
		next.ServeHTTP(w, r)
	})
}
