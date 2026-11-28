package deps

import rego.v1

# Política de dependencias: toda dependencia debe estar fijada con '==' (reproducibilidad
# y trazabilidad del SBOM) y no puede pertenecer a la lista de paquetes prohibidos.

prohibidos := {"pycrypto", "insecure-package"}

deny contains sprintf("Dependencia sin versión fija: '%s' (use ==)", [d.line]) if {
	some d in input.dependencies
	d.op != "=="
}

deny contains sprintf("Dependencia prohibida por la organización: '%s'", [d.name]) if {
	some d in input.dependencies
	d.name in prohibidos
}

deny contains "requirements.txt no contiene dependencias" if {
	count(input.dependencies) == 0
}
