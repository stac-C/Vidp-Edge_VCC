# Terraform (Princesse, en binôme avec Claudy)

```bash
aws configure --profile vidp        # utilisateur IAM non-root, MFA activé ; clés JAMAIS dans le dépôt
export AWS_PROFILE=vidp
cd infra/terraform
terraform init && terraform plan    # critère de fin de phase 1 : plan sans erreur
# terraform apply uniquement après validation en équipe (coûts !)
```
Phase 4 : ajout de l'instance EC2, du security group (ports minimaux) et du rôle IAM de l'API.
