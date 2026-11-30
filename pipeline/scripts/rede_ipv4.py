"""21/11: nesta rede o IPv6 até ao Google fica pendurado (timeout), o IPv4 responde em 60 ms.
Importar este módulo faz o Python preferir IPv4 (só filtra quando existe endereço IPv4; senão deixa como está)."""
import socket

_orig = socket.getaddrinfo


def _so_ipv4(host, port, family=0, *args, **kw):
    res = _orig(host, port, family, *args, **kw)
    v4 = [r for r in res if r[0] == socket.AF_INET]
    return v4 or res


if getattr(socket.getaddrinfo, "__name__", "") != "_so_ipv4":
    socket.getaddrinfo = _so_ipv4
