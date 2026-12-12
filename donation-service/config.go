package main

import (
	"errors"
	"fmt"
	"os"
	"strconv"
	"time"
)

// Config vem das variáveis de ambiente. Valores sensíveis não têm default.
type Config struct {
	Port        string
	DatabaseURL string
	LogLevel    string

	DBMaxOpenConns    int
	DBMaxIdleConns    int
	DBConnMaxLifetime time.Duration
	DBConnectTimeout  time.Duration

	AWSRegion string
	SQSURL    string

	OutboxPollInterval time.Duration
	OutboxBatchSize    int

	ShutdownTimeout time.Duration
}

func LoadConfig() (Config, error) {
	cfg := Config{
		Port:               getEnv("PORT", "8082"),
		DatabaseURL:        os.Getenv("DATABASE_URL"),
		LogLevel:           getEnv("LOG_LEVEL", "info"),
		AWSRegion:          os.Getenv("AWS_REGION"),
		SQSURL:             os.Getenv("AWS_SQS_URL"),
		DBMaxOpenConns:     10,
		DBMaxIdleConns:     5,
		DBConnMaxLifetime:  30 * time.Minute,
		DBConnectTimeout:   60 * time.Second,
		OutboxPollInterval: time.Second,
		OutboxBatchSize:    50,
		ShutdownTimeout:    20 * time.Second,
	}

	if cfg.DatabaseURL == "" {
		return cfg, errors.New("DATABASE_URL é obrigatória")
	}
	if (cfg.SQSURL == "") != (cfg.AWSRegion == "") {
		return cfg, errors.New("AWS_SQS_URL e AWS_REGION devem ser definidas juntas")
	}

	var err error
	if cfg.DBMaxOpenConns, err = getEnvInt("DB_MAX_OPEN_CONNS", cfg.DBMaxOpenConns); err != nil {
		return cfg, err
	}
	if cfg.DBMaxIdleConns, err = getEnvInt("DB_MAX_IDLE_CONNS", cfg.DBMaxIdleConns); err != nil {
		return cfg, err
	}
	if cfg.OutboxBatchSize, err = getEnvInt("OUTBOX_BATCH_SIZE", cfg.OutboxBatchSize); err != nil {
		return cfg, err
	}
	if cfg.DBConnMaxLifetime, err = getEnvDuration("DB_CONN_MAX_LIFETIME", cfg.DBConnMaxLifetime); err != nil {
		return cfg, err
	}
	if cfg.DBConnectTimeout, err = getEnvDuration("DB_CONNECT_TIMEOUT", cfg.DBConnectTimeout); err != nil {
		return cfg, err
	}
	if cfg.OutboxPollInterval, err = getEnvDuration("OUTBOX_POLL_INTERVAL", cfg.OutboxPollInterval); err != nil {
		return cfg, err
	}
	if cfg.ShutdownTimeout, err = getEnvDuration("SHUTDOWN_TIMEOUT", cfg.ShutdownTimeout); err != nil {
		return cfg, err
	}
	return cfg, nil
}

// SQSEnabled é falso no ambiente local (sem AWS_SQS_URL); aí os eventos só vão para o log.
func (c Config) SQSEnabled() bool { return c.SQSURL != "" }

func getEnv(key, def string) string {
	if v := os.Getenv(key); v != "" {
		return v
	}
	return def
}

func getEnvInt(key string, def int) (int, error) {
	v := os.Getenv(key)
	if v == "" {
		return def, nil
	}
	n, err := strconv.Atoi(v)
	if err != nil || n <= 0 {
		return 0, fmt.Errorf("%s deve ser um inteiro positivo (recebido %q)", key, v)
	}
	return n, nil
}

func getEnvDuration(key string, def time.Duration) (time.Duration, error) {
	v := os.Getenv(key)
	if v == "" {
		return def, nil
	}
	d, err := time.ParseDuration(v)
	if err != nil || d <= 0 {
		return 0, fmt.Errorf("%s deve ser uma duração positiva, ex.: 30s (recebido %q)", key, v)
	}
	return d, nil
}
