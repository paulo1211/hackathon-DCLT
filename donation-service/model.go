package main

import (
	"math"
	"strings"
	"time"
	"unicode/utf8"
)

const (
	StatusApproved = "APPROVED"

	// mesmos limites das colunas NUMERIC(10,2) e VARCHAR(100)
	maxAmount         = 99_999_999.99
	maxDonorNameRunes = 100
	maxIdempotencyKey = 128

	EventDonationCreated = "DonationCreated"
)

type Donation struct {
	ID        int       `json:"id"`
	NgoID     int       `json:"ngo_id"`
	Amount    float64   `json:"amount"`
	DonorName string    `json:"donor_name"`
	Status    string    `json:"status"`
	CreatedAt time.Time `json:"created_at"`
}

// DonationInput é o corpo do POST /donations; id, status e created_at enviados pelo cliente são ignorados.
type DonationInput struct {
	NgoID     int     `json:"ngo_id"`
	Amount    float64 `json:"amount"`
	DonorName string  `json:"donor_name"`
}

type FieldErrors map[string]string

func (in *DonationInput) Validate() FieldErrors {
	errs := FieldErrors{}
	in.DonorName = strings.TrimSpace(in.DonorName)

	if in.NgoID <= 0 {
		errs["ngo_id"] = "deve ser um inteiro positivo"
	}
	switch {
	case math.IsNaN(in.Amount) || math.IsInf(in.Amount, 0) || in.Amount <= 0:
		errs["amount"] = "deve ser maior que zero"
	case in.Amount > maxAmount:
		errs["amount"] = "excede o valor máximo permitido"
	case !hasAtMostTwoDecimals(in.Amount):
		errs["amount"] = "deve ter no máximo 2 casas decimais"
	}
	switch n := utf8.RuneCountInString(in.DonorName); {
	case n == 0:
		errs["donor_name"] = "é obrigatório"
	case n > maxDonorNameRunes:
		errs["donor_name"] = "deve ter no máximo 100 caracteres"
	}
	if len(errs) == 0 {
		return nil
	}
	return errs
}

// SameAs compara uma repetição com a doação já gravada sob a mesma Idempotency-Key.
func (in DonationInput) SameAs(d Donation) bool {
	return in.NgoID == d.NgoID && in.DonorName == d.DonorName && math.Abs(in.Amount-d.Amount) < 0.001
}

func hasAtMostTwoDecimals(v float64) bool {
	cents := v * 100
	return math.Abs(cents-math.Round(cents)) < 1e-6
}

func validIdempotencyKey(k string) bool {
	if len(k) == 0 || len(k) > maxIdempotencyKey {
		return false
	}
	for _, r := range k {
		if r < 0x21 || r > 0x7e { // ASCII visível, sem espaços
			return false
		}
	}
	return true
}
