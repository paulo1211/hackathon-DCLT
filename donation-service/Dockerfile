FROM docker.io/library/golang:1.26-alpine AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /out/donation-service .

FROM gcr.io/distroless/static-debian13:nonroot
COPY --from=build /out/donation-service /donation-service
USER 65532:65532
EXPOSE 8082
ENTRYPOINT ["/donation-service"]
