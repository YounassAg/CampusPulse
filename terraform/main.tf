terraform {
  required_providers {
    oci   = { source = "oracle/oci" }
    local = { source = "hashicorp/local" }
  }
}

provider "oci" {
  region = var.region
}

variable "region" {
  type = string
}

variable "compartment_id" {
  type = string
}

variable "ssh_public_keys" {
  type = list(string)
}

variable "admin_cidrs" {
  type = list(string)
}

variable "http_cidrs" {
  type = list(string)
}

variable "shape" {
  type    = string
  default = "VM.Standard.E4.Flex"
}

variable "memory_gb" {
  type    = number
  default = 8
}

data "oci_identity_availability_domains" "ads" {
  compartment_id = var.compartment_id
}

data "oci_core_images" "ubuntu" {
  compartment_id           = var.compartment_id
  operating_system         = "Canonical Ubuntu"
  operating_system_version = "24.04"
  shape                    = var.shape
  sort_by                  = "TIMECREATED"
  sort_order               = "DESC"
}

resource "oci_core_vcn" "main" {
  compartment_id = var.compartment_id
  cidr_blocks    = ["10.0.0.0/16"]
  display_name   = "campuspulse"
}

resource "oci_core_internet_gateway" "igw" {
  compartment_id = var.compartment_id
  vcn_id         = oci_core_vcn.main.id
}

resource "oci_core_route_table" "public" {
  compartment_id = var.compartment_id
  vcn_id         = oci_core_vcn.main.id

  route_rules {
    destination       = "0.0.0.0/0"
    network_entity_id = oci_core_internet_gateway.igw.id
  }
}

resource "oci_core_security_list" "nodes" {
  compartment_id = var.compartment_id
  vcn_id         = oci_core_vcn.main.id

  egress_security_rules {
    destination = "0.0.0.0/0"
    protocol    = "all"
  }

  ingress_security_rules {
    source   = "10.0.0.0/16"
    protocol = "all"
  }

  dynamic "ingress_security_rules" {
    for_each = var.admin_cidrs
    content {
      source   = ingress_security_rules.value
      protocol = "6"
      tcp_options {
        min = 22
        max = 22
      }
    }
  }

  dynamic "ingress_security_rules" {
    for_each = var.http_cidrs
    content {
      source   = ingress_security_rules.value
      protocol = "6"
      tcp_options {
        min = 80
        max = 80
      }
    }
  }
}

resource "oci_core_subnet" "public" {
  compartment_id    = var.compartment_id
  vcn_id            = oci_core_vcn.main.id
  cidr_block        = "10.0.1.0/24"
  route_table_id    = oci_core_route_table.public.id
  security_list_ids = [oci_core_security_list.nodes.id]
}

resource "oci_core_instance" "node" {
  for_each = {
    "k3s-master" = "10.0.1.10"
    "k3s-worker" = "10.0.1.11"
  }

  availability_domain = data.oci_identity_availability_domains.ads.availability_domains[0].name
  compartment_id      = var.compartment_id
  display_name        = each.key
  shape               = var.shape

  shape_config {
    ocpus         = 1
    memory_in_gbs = var.memory_gb
  }

  source_details {
    source_type = "image"
    source_id   = data.oci_core_images.ubuntu.images[0].id
  }

  create_vnic_details {
    subnet_id        = oci_core_subnet.public.id
    private_ip       = each.value
    assign_public_ip = true
  }

  metadata = {
    ssh_authorized_keys = join("\n", var.ssh_public_keys)
  }

  lifecycle {
    ignore_changes = [source_details[0].source_id]
  }
}

resource "local_file" "inventory" {
  filename = "${path.module}/../ansible/inventory.ini"
  content  = <<-EOT
    [master]
    k3s-master ansible_host=${oci_core_instance.node["k3s-master"].public_ip} private_ip=10.0.1.10

    [worker]
    k3s-worker ansible_host=${oci_core_instance.node["k3s-worker"].public_ip}

    [all:vars]
    ansible_user=ubuntu
  EOT
}

output "public_ips" {
  value = { for name, vm in oci_core_instance.node : name => vm.public_ip }
}
