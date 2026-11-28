package docker_test

import rego.v1

import data.docker

permitido := {"stages": 1, "instructions": [
	{"cmd": "from", "value": "python:3.12-slim", "stage": 0},
	{"cmd": "user", "value": "10001:10001", "stage": 0},
]}

test_dockerfile_permitido if {
	count(docker.deny) == 0 with input as permitido
}

test_denegado_sin_user if {
	docker.deny["La etapa final no declara USER: el contenedor se ejecutaría como root"] with input as {
		"stages": 1,
		"instructions": [{"cmd": "from", "value": "python:3.12-slim", "stage": 0}],
	}
}

test_denegado_user_root if {
	count(docker.deny) > 0 with input as {"stages": 1, "instructions": [
		{"cmd": "from", "value": "python:3.12-slim", "stage": 0},
		{"cmd": "user", "value": "root", "stage": 0},
	]}
}

test_denegado_latest if {
	count(docker.deny) > 0 with input as {"stages": 1, "instructions": [
		{"cmd": "from", "value": "python:latest", "stage": 0},
		{"cmd": "user", "value": "10001", "stage": 0},
	]}
}

test_denegado_secreto_en_env if {
	count(docker.deny) > 0 with input as {"stages": 1, "instructions": [
		{"cmd": "from", "value": "python:3.12-slim", "stage": 0},
		{"cmd": "env", "value": "APP_JWT_SECRET=abc123", "stage": 0},
		{"cmd": "user", "value": "10001", "stage": 0},
	]}
}

test_user_en_etapa_builder_no_cuenta if {
	count(docker.deny) > 0 with input as {"stages": 2, "instructions": [
		{"cmd": "from", "value": "python:3.12-slim AS builder", "stage": 0},
		{"cmd": "user", "value": "10001", "stage": 0},
		{"cmd": "from", "value": "python:3.12-slim", "stage": 1},
	]}
}
