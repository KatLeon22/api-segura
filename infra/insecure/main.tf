# ⚠️ CONFIGURACIÓN INSEGURA DE LABORATORIO - solo para análisis estático con Checkov.
# No se aprovisiona (no ejecutar terraform apply).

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

resource "aws_security_group" "api" {
  name   = "api-recursos-sg"
  vpc_id = "vpc-00000000000000000"

  # Inseguro: SSH y RDP abiertos a Internet, sin descripción
  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    from_port   = 3389
    to_port     = 3389
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  # Inseguro: API en HTTP plano expuesta a Internet
  ingress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# Inseguro: volumen de datos sin cifrar
resource "aws_ebs_volume" "datos" {
  availability_zone = "us-east-1a"
  size              = 10
  encrypted         = false
}
