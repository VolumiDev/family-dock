# Family Dock

## Contexto
Panel familiar en una tablet vieja (Samsung SM-T230 de 7", Android 4.4.2, Chrome 81) fija en la cocina, accesible también desde los móviles. Para una sola familia: tareas y calendario por usuario, calendario combinado, lista de la compra y notas.

Stack: Python + FastAPI, plantillas Jinja (HTML de servidor, JavaScript mínimo), PostgreSQL, Docker. En un servidor de casa, con VPN para el acceso desde fuera.

Decisiones caras de cambiar: permisos por roles. Todos entran con su PIN.
- **Niño:** ve todo y marca como hechas sus propias tareas; no crea, edita ni borra nada.
- **Adulto:** crea, edita y borra lo de cualquiera.
- **Admin:** lo mismo que un adulto y además gestiona usuarios.

## Backlog
El backlog y las pantallas están en `/home/diego/06-second-brain/second-brain-obsidian/02-maquina/05-projects/02-family-dock/backlog.md`.
