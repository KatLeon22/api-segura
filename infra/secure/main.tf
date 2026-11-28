# Configuración CORREGIDA. Solo análisis estático (no se aprovisiona).

terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = "us-east-1"
}

variable "red_interna_cidr" {
  description = "Rango de la red corporativa autorizada a consumir la API"
  type        = string
  default     = "10.0.0.0/16"
}

data "aws_caller_identity" "actual" {}

resource "aws_security_group" "api" {
  name        = "api-recursos-sg"
  description = "Acceso a la API de recursos internos solo desde la red corporativa"
  vpc_id      = "vpc-00000000000000000"

  # Corrección: sin SSH/RDP públicos; solo HTTPS desde la red interna
  ingress {
    description = "HTTPS desde la red corporativa"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = [var.red_interna_cidr]
  }

  egress {
    description = "Respuestas y consultas solo hacia la red interna"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = [var.red_interna_cidr]
  }
}

resource "aws_kms_key" "datos" {
  description         = "Clave gestionada por el cliente para el volumen de datos de la API"
  enable_key_rotation = true
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "AdministracionDeLaCuenta"
      Effect    = "Allow"
      Principal = { AWS = "arn:aws:iam::${data.aws_caller_identity.actual.account_id}:root" }
      Action    = "kms:*"
      Resource  = "*"
    }]
  })
}

# Corrección: volumen cifrado con CMK
resource "aws_ebs_volume" "datos" {
  availability_zone = "us-east-1a"
  size              = 10
  encrypted         = true
  kms_key_id        = aws_kms_key.datos.arn
}
