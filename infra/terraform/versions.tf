terraform {
  required_version = ">= 1.6"
  required_providers {
    aws    = { source = "hashicorp/aws", version = "~> 5.0" }
    random = { source = "hashicorp/random", version = "~> 3.6" }
  }
}
provider "aws" {
  region = var.region
  # Les identifiants viennent de l'environnement ou d'un profil AWS CLI : jamais du code ni du dépôt.
}
