package main

import (
	"context"
	"fmt"
	"strconv"

	"github.com/aws/aws-sdk-go-v2/aws"
	"github.com/aws/aws-sdk-go-v2/config"
	"github.com/aws/aws-sdk-go-v2/service/sqs"
	"github.com/aws/aws-sdk-go-v2/service/sqs/types"
	"go.opentelemetry.io/contrib/instrumentation/github.com/aws/aws-sdk-go-v2/otelaws"
	"go.opentelemetry.io/otel"
	"go.opentelemetry.io/otel/propagation"
)

// sqsAPI permite usar um fake nos testes.
type sqsAPI interface {
	SendMessage(ctx context.Context, in *sqs.SendMessageInput, optFns ...func(*sqs.Options)) (*sqs.SendMessageOutput, error)
}

type SQSPublisher struct {
	client   sqsAPI
	queueURL string
}

// As credenciais vêm da cadeia padrão do SDK. AWS_ENDPOINT_URL aponta para o LocalStack.
func NewSQSPublisher(ctx context.Context, region, queueURL string) (*SQSPublisher, error) {
	awsCfg, err := config.LoadDefaultConfig(ctx, config.WithRegion(region))
	if err != nil {
		return nil, fmt.Errorf("carregar configuração AWS: %w", err)
	}
	otelaws.AppendMiddlewares(&awsCfg.APIOptions)
	return &SQSPublisher{client: sqs.NewFromConfig(awsCfg), queueURL: queueURL}, nil
}

func (p *SQSPublisher) Publish(ctx context.Context, e OutboxEvent) error {
	// corpo igual ao do código original; os metadados vão nos atributos
	attrs := map[string]types.MessageAttributeValue{
		"event_id":    {DataType: aws.String("String"), StringValue: aws.String(strconv.FormatInt(e.ID, 10))},
		"event_type":  {DataType: aws.String("String"), StringValue: aws.String(e.EventType)},
		"donation_id": {DataType: aws.String("Number"), StringValue: aws.String(strconv.Itoa(e.DonationID))},
	}
	// traceparent nos atributos: o consumidor da fila consegue continuar o mesmo trace
	carrier := propagation.MapCarrier{}
	otel.GetTextMapPropagator().Inject(ctx, carrier)
	for k, v := range carrier {
		attrs[k] = types.MessageAttributeValue{DataType: aws.String("String"), StringValue: aws.String(v)}
	}
	_, err := p.client.SendMessage(ctx, &sqs.SendMessageInput{
		QueueUrl:          aws.String(p.queueURL),
		MessageBody:       aws.String(string(e.Payload)),
		MessageAttributes: attrs,
	})
	return err
}
