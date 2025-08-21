variable "aws_region" {
  description = "Região AWS onde os recursos serão criados"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Nome do projeto"
  type        = string
  default     = "risk-pipeline"
}

variable "environment" {
  description = "Ambiente (dev, staging, prod)"
  type        = string
  default     = "dev"
}

variable "vpc_cidr" {
  description = "CIDR block para a VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "public_subnet_cidr" {
  description = "CIDR block para subnet pública"
  type        = string
  default     = "10.0.1.0/24"
}

variable "private_subnet_cidr" {
  description = "CIDR block para subnet privada"
  type        = string
  default     = "10.0.2.0/24"
}

variable "task_cpu" {
  description = "CPU units para a task ECS"
  type        = number
  default     = 256
}

variable "task_memory" {
  description = "Memória (MiB) para a task ECS"
  type        = number
  default     = 512
}

variable "service_desired_count" {
  description = "Número desejado de instâncias do serviço ECS"
  type        = number
  default     = 1
}

variable "mongodb_uri" {
  description = "URI de conexão com MongoDB Atlas"
  type        = string
  sensitive   = true
}
