package docker

import rego.v1

# Política de configuración de contenedores. Cualquier mensaje en `deny` = BLOQUEO.
# `warn` = advertencia (se informa, no bloquea).

final_stage := input.stages - 1

final_instructions := [i | some i in input.instructions; i.stage == final_stage]

# 1) La etapa final debe declarar un USER distinto de root/0.
deny contains "La etapa final no declara USER: el contenedor se ejecutaría como root" if {
	count([i | some i in final_instructions; i.cmd == "user"]) == 0
}

deny contains sprintf("USER '%s' es root: use un UID sin privilegios", [i.value]) if {
	some i in final_instructions
	i.cmd == "user"
	user := split(i.value, ":")[0]
	user in {"root", "0"}
}

# 2) Imagen base con etiqueta explícita (no 'latest' ni sin etiqueta).
deny contains sprintf("Imagen base sin versión fija: '%s'", [image]) if {
	some i in input.instructions
	i.cmd == "from"
	image := split(i.value, " ")[0]
	not contains(image, "@sha256:")
	not contains(image, ":")
}

deny contains sprintf("Imagen base con etiqueta 'latest': '%s'", [image]) if {
	some i in input.instructions
	i.cmd == "from"
	image := split(i.value, " ")[0]
	endswith(image, ":latest")
}

# 3) Prohibido ADD desde URL remota (contenido no verificado).
deny contains sprintf("ADD descarga contenido remoto sin verificación: '%s'", [i.value]) if {
	some i in input.instructions
	i.cmd == "add"
	regex.match(`https?://`, i.value)
}

# 4) Prohibidos secretos en ENV/ARG.
deny contains sprintf("Posible secreto embebido en %s: '%s'", [upper(i.cmd), i.value]) if {
	some i in input.instructions
	i.cmd in {"env", "arg"}
	regex.match(`(?i)(password|passwd|secret|token|api_?key)[A-Z_]*\s*=\s*\S+`, i.value)
}

# Advertencia: se recomienda fijar la base por digest.
warn contains sprintf("Imagen base no fijada por digest: '%s'", [image]) if {
	some i in input.instructions
	i.cmd == "from"
	image := split(i.value, " ")[0]
	not contains(image, "@sha256:")
}
