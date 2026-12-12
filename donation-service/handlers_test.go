package main

import (
	"context"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync"
	"testing"
	"time"
)

type fakeStore struct {
	mu        sync.Mutex
	donations []Donation
	byKey     map[string]Donation
	pingErr   error
	createErr error
	listErr   error
	lastLimit int
	lastBefor int
}

func newFakeStore() *fakeStore { return &fakeStore{byKey: map[string]Donation{}} }

func (f *fakeStore) Ping(context.Context) error { return f.pingErr }

func (f *fakeStore) CreateDonation(_ context.Context, in DonationInput, status, key string) (Donation, bool, error) {
	f.mu.Lock()
	defer f.mu.Unlock()
	if f.createErr != nil {
		return Donation{}, false, f.createErr
	}
	if d, ok := f.byKey[key]; ok && key != "" {
		return d, false, nil
	}
	d := Donation{ID: len(f.donations) + 1, NgoID: in.NgoID, Amount: in.Amount, DonorName: in.DonorName, Status: status, CreatedAt: time.Now()}
	f.donations = append(f.donations, d)
	if key != "" {
		f.byKey[key] = d
	}
	return d, true, nil
}

func (f *fakeStore) ListDonations(_ context.Context, limit, beforeID int) ([]Donation, error) {
	f.lastLimit, f.lastBefor = limit, beforeID
	if f.listErr != nil {
		return nil, f.listErr
	}
	out := []Donation{}
	for i := len(f.donations) - 1; i >= 0 && len(out) < limit; i-- {
		if beforeID == 0 || f.donations[i].ID < beforeID {
			out = append(out, f.donations[i])
		}
	}
	return out, nil
}

func (f *fakeStore) ClaimOutbox(context.Context, int, time.Duration) ([]OutboxEvent, error) {
	return nil, nil
}
func (f *fakeStore) MarkPublished(context.Context, int64) error                     { return nil }
func (f *fakeStore) MarkFailed(context.Context, int64, string, time.Duration) error { return nil }

func testLogger() *slog.Logger { return slog.New(slog.NewJSONHandler(io.Discard, nil)) }

func do(t *testing.T, h http.Handler, method, path, body string, headers map[string]string) *httptest.ResponseRecorder {
	t.Helper()
	req := httptest.NewRequest(method, path, strings.NewReader(body))
	for k, v := range headers {
		req.Header.Set(k, v)
	}
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	return rec
}

func TestHealthEndpoints(t *testing.T) {
	store := newFakeStore()
	app := NewApp(store, testLogger())
	h := app.Routes()

	for _, p := range []string{"/health", "/health/live", "/health/ready"} {
		if rec := do(t, h, http.MethodGet, p, "", nil); rec.Code != http.StatusOK {
			t.Errorf("%s: status %d, esperado 200", p, rec.Code)
		}
	}

	store.pingErr = errors.New("db down")
	if rec := do(t, h, http.MethodGet, "/health/ready", "", nil); rec.Code != http.StatusServiceUnavailable {
		t.Errorf("ready com banco fora: status %d, esperado 503", rec.Code)
	}
	if rec := do(t, h, http.MethodGet, "/health/live", "", nil); rec.Code != http.StatusOK {
		t.Errorf("live não deve depender do banco: status %d", rec.Code)
	}

	store.pingErr = nil
	app.shuttingDown.Store(true)
	if rec := do(t, h, http.MethodGet, "/health/ready", "", nil); rec.Code != http.StatusServiceUnavailable {
		t.Errorf("ready durante shutdown: status %d, esperado 503", rec.Code)
	}
}

func TestCreateDonation(t *testing.T) {
	store := newFakeStore()
	h := NewApp(store, testLogger()).Routes()

	rec := do(t, h, http.MethodPost, "/donations", `{"ngo_id":1,"amount":50.25,"donor_name":"  Maria  "}`, nil)
	if rec.Code != http.StatusCreated {
		t.Fatalf("status %d, esperado 201: %s", rec.Code, rec.Body)
	}
	var d Donation
	if err := json.Unmarshal(rec.Body.Bytes(), &d); err != nil {
		t.Fatal(err)
	}
	if d.ID != 1 || d.Status != StatusApproved || d.DonorName != "Maria" || d.Amount != 50.25 {
		t.Errorf("doação inesperada: %+v", d)
	}
}

func TestCreateDonationValidation(t *testing.T) {
	h := NewApp(newFakeStore(), testLogger()).Routes()
	cases := map[string]struct {
		body  string
		field string
	}{
		"json inválido":      {`{"ngo_id":`, ""},
		"dois objetos":       {`{"ngo_id":1,"amount":1,"donor_name":"a"}{}`, ""},
		"tipo errado":        {`{"ngo_id":"1","amount":1,"donor_name":"a"}`, ""},
		"amount zero":        {`{"ngo_id":1,"amount":0,"donor_name":"a"}`, "amount"},
		"amount negativo":    {`{"ngo_id":1,"amount":-10,"donor_name":"a"}`, "amount"},
		"amount 3 decimais":  {`{"ngo_id":1,"amount":1.234,"donor_name":"a"}`, "amount"},
		"amount muito alto":  {`{"ngo_id":1,"amount":100000000,"donor_name":"a"}`, "amount"},
		"ngo_id ausente":     {`{"amount":10,"donor_name":"a"}`, "ngo_id"},
		"donor_name vazio":   {`{"ngo_id":1,"amount":10,"donor_name":"   "}`, "donor_name"},
		"donor_name extenso": {`{"ngo_id":1,"amount":10,"donor_name":"` + strings.Repeat("x", 101) + `"}`, "donor_name"},
	}
	for name, tc := range cases {
		t.Run(name, func(t *testing.T) {
			rec := do(t, h, http.MethodPost, "/donations", tc.body, nil)
			if rec.Code != http.StatusBadRequest {
				t.Fatalf("status %d, esperado 400: %s", rec.Code, rec.Body)
			}
			if tc.field != "" && !strings.Contains(rec.Body.String(), `"`+tc.field+`"`) {
				t.Errorf("resposta não aponta o campo %q: %s", tc.field, rec.Body)
			}
		})
	}
}

func TestCreateDonationIdempotency(t *testing.T) {
	store := newFakeStore()
	h := NewApp(store, testLogger()).Routes()
	body := `{"ngo_id":2,"amount":10,"donor_name":"João"}`
	hdr := map[string]string{"Idempotency-Key": "pedido-123"}

	first := do(t, h, http.MethodPost, "/donations", body, hdr)
	second := do(t, h, http.MethodPost, "/donations", body, hdr)

	if first.Code != http.StatusCreated || second.Code != http.StatusOK {
		t.Fatalf("status %d/%d, esperado 201/200", first.Code, second.Code)
	}
	if second.Header().Get("Idempotent-Replayed") != "true" {
		t.Error("repetição deveria ter o header Idempotent-Replayed")
	}
	if len(store.donations) != 1 {
		t.Errorf("%d doações gravadas, esperado 1", len(store.donations))
	}

	conflict := do(t, h, http.MethodPost, "/donations", `{"ngo_id":2,"amount":99,"donor_name":"João"}`, hdr)
	if conflict.Code != http.StatusConflict {
		t.Errorf("mesma chave com outro payload: status %d, esperado 409", conflict.Code)
	}

	bad := do(t, h, http.MethodPost, "/donations", body, map[string]string{"Idempotency-Key": "tem espaço"})
	if bad.Code != http.StatusBadRequest {
		t.Errorf("chave inválida: status %d, esperado 400", bad.Code)
	}
}

func TestCreateDonationStoreError(t *testing.T) {
	store := newFakeStore()
	store.createErr = errors.New("boom")
	rec := do(t, NewApp(store, testLogger()).Routes(), http.MethodPost, "/donations", `{"ngo_id":1,"amount":5,"donor_name":"a"}`, nil)
	if rec.Code != http.StatusInternalServerError {
		t.Fatalf("status %d, esperado 500", rec.Code)
	}
	if strings.Contains(rec.Body.String(), "boom") {
		t.Error("detalhes internos não devem vazar para o cliente")
	}
}

func TestListDonationsPagination(t *testing.T) {
	store := newFakeStore()
	h := NewApp(store, testLogger()).Routes()
	for i := 0; i < 5; i++ {
		do(t, h, http.MethodPost, "/donations", `{"ngo_id":1,"amount":1,"donor_name":"a"}`, nil)
	}

	rec := do(t, h, http.MethodGet, "/donations?limit=2", "", nil)
	if rec.Code != http.StatusOK {
		t.Fatalf("status %d", rec.Code)
	}
	var page []Donation
	_ = json.Unmarshal(rec.Body.Bytes(), &page)
	if len(page) != 2 || page[0].ID != 5 || page[1].ID != 4 {
		t.Fatalf("página inesperada: %+v", page)
	}
	if got := rec.Header().Get("X-Next-Before-Id"); got != "4" {
		t.Errorf("X-Next-Before-Id = %q, esperado 4", got)
	}

	rec = do(t, h, http.MethodGet, "/donations?limit=2&before_id=4", "", nil)
	_ = json.Unmarshal(rec.Body.Bytes(), &page)
	if len(page) != 2 || page[0].ID != 3 {
		t.Errorf("segunda página inesperada: %+v", page)
	}

	do(t, h, http.MethodGet, "/donations", "", nil)
	if store.lastLimit != defaultPageSize {
		t.Errorf("limite padrão %d, esperado %d", store.lastLimit, defaultPageSize)
	}

	for _, q := range []string{"limit=0", "limit=101", "limit=abc", "before_id=-1"} {
		if rec := do(t, h, http.MethodGet, "/donations?"+q, "", nil); rec.Code != http.StatusBadRequest {
			t.Errorf("%s: status %d, esperado 400", q, rec.Code)
		}
	}
}

func TestListDonationsEmptyIsArray(t *testing.T) {
	rec := do(t, NewApp(newFakeStore(), testLogger()).Routes(), http.MethodGet, "/donations", "", nil)
	if strings.TrimSpace(rec.Body.String()) != "[]" {
		t.Errorf("lista vazia deve ser [], veio %q", rec.Body.String())
	}
}

func TestListDonationsStoreError(t *testing.T) {
	store := newFakeStore()
	store.listErr = errors.New("boom")
	rec := do(t, NewApp(store, testLogger()).Routes(), http.MethodGet, "/donations", "", nil)
	if rec.Code != http.StatusInternalServerError {
		t.Errorf("status %d, esperado 500", rec.Code)
	}
}

func TestMethodNotAllowedAndNotFound(t *testing.T) {
	h := NewApp(newFakeStore(), testLogger()).Routes()
	rec := do(t, h, http.MethodDelete, "/donations", "", nil)
	if rec.Code != http.StatusMethodNotAllowed || rec.Header().Get("Allow") == "" {
		t.Errorf("DELETE: status %d allow=%q", rec.Code, rec.Header().Get("Allow"))
	}
	if rec := do(t, h, http.MethodGet, "/nada", "", nil); rec.Code != http.StatusNotFound {
		t.Errorf("rota inexistente: status %d", rec.Code)
	}
}

func TestRecovererReturns500(t *testing.T) {
	app := NewApp(newFakeStore(), testLogger())
	h := app.recoverer(http.HandlerFunc(func(http.ResponseWriter, *http.Request) { panic("x") }))
	if rec := do(t, h, http.MethodGet, "/", "", nil); rec.Code != http.StatusInternalServerError {
		t.Errorf("status %d, esperado 500", rec.Code)
	}
}
