package deps_test

import rego.v1

import data.deps

test_permitido_fijado if {
	count(deps.deny) == 0 with input as {"dependencies": [
		{"name": "fastapi", "op": "==", "version": "1.0.0", "line": "fastapi==1.0.0"},
	]}
}

test_denegado_sin_version if {
	count(deps.deny) == 1 with input as {"dependencies": [
		{"name": "fastapi", "op": "", "version": "", "line": "fastapi"},
	]}
}

test_denegado_rango if {
	count(deps.deny) == 1 with input as {"dependencies": [
		{"name": "fastapi", "op": ">=", "version": "0.1", "line": "fastapi>=0.1"},
	]}
}

test_denegado_prohibido if {
	count(deps.deny) > 0 with input as {"dependencies": [
		{"name": "pycrypto", "op": "==", "version": "2.6.1", "line": "pycrypto==2.6.1"},
	]}
}
