import jwt


def sin_algoritmos(token, key):
    # ruleid: jwt-decode-inseguro
    return jwt.decode(token, key)


def firma_desactivada(token, key):
    # ruleid: jwt-decode-inseguro
    return jwt.decode(token, key, algorithms=["HS256"], options={"verify_signature": False})


def correcto(token, key):
    # ok: jwt-decode-inseguro
    return jwt.decode(token, key, algorithms=["HS256"], audience="api-recursos")
