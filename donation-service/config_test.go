package main

import (
	"testing"
	"time"
)

func TestLoadConfig(t *testing.T) {
	t.Setenv("DATABASE_URL", "postgres://x")
	t.Setenv("AWS_SQS_URL", "")
	t.Setenv("AWS_REGION", "")
	cfg, err := LoadConfig()
	if err != nil {
		t.Fatal(err)
	}
	if cfg.Port != "8082" || cfg.SQSEnabled() || cfg.OutboxPollInterval != time.Second {
		t.Errorf("defaults inesperados: %+v", cfg)
	}

	t.Setenv("DB_MAX_OPEN_CONNS", "25")
	t.Setenv("OUTBOX_POLL_INTERVAL", "250ms")
	cfg, err = LoadConfig()
	if err != nil || cfg.DBMaxOpenConns != 25 || cfg.OutboxPollInterval != 250*time.Millisecond {
		t.Errorf("overrides não aplicados: %+v err=%v", cfg, err)
	}
}

func TestLoadConfigErrors(t *testing.T) {
	cases := map[string]map[string]string{
		"sem DATABASE_URL":     {"DATABASE_URL": ""},
		"SQS sem região":       {"DATABASE_URL": "x", "AWS_SQS_URL": "u", "AWS_REGION": ""},
		"inteiro inválido":     {"DATABASE_URL": "x", "DB_MAX_OPEN_CONNS": "abc"},
		"duração inválida":     {"DATABASE_URL": "x", "SHUTDOWN_TIMEOUT": "10"},
		"duração não positiva": {"DATABASE_URL": "x", "DB_CONNECT_TIMEOUT": "-1s"},
	}
	for name, env := range cases {
		t.Run(name, func(t *testing.T) {
			for _, k := range []string{"AWS_SQS_URL", "AWS_REGION", "DB_MAX_OPEN_CONNS", "SHUTDOWN_TIMEOUT", "DB_CONNECT_TIMEOUT"} {
				t.Setenv(k, "")
			}
			for k, v := range env {
				t.Setenv(k, v)
			}
			if _, err := LoadConfig(); err == nil {
				t.Error("esperado erro")
			}
		})
	}
}

func TestValidIdempotencyKey(t *testing.T) {
	for k, want := range map[string]bool{
		"abc-123": true, "": false, "com espaço": false, "acentuação": false,
		string(make([]byte, 129)): false,
	} {
		if got := validIdempotencyKey(k); got != want {
			t.Errorf("validIdempotencyKey(%q) = %v", k, got)
		}
	}
}
