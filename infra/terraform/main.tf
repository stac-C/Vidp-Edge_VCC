resource "random_id" "suffix" {
  byte_length = 4
}

# Bucket des extraits vidéo transférés par l'Edge (phase 1 : bucket de test).
resource "aws_s3_bucket" "clips" {
  bucket = "${var.project}-clips-${random_id.suffix.hex}"
  tags   = { Project = var.project }
}
resource "aws_s3_bucket_public_access_block" "clips" {
  bucket                  = aws_s3_bucket.clips.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
resource "aws_s3_bucket_versioning" "clips" {
  bucket = aws_s3_bucket.clips.id
  versioning_configuration { status = "Enabled" }
}
resource "aws_s3_bucket_server_side_encryption_configuration" "clips" {
  bucket = aws_s3_bucket.clips.id
  rule {
    apply_server_side_encryption_by_default { sse_algorithm = "AES256" }
  }
}
