# Publicar a API na infraestrutura do cliente

A API é uma aplicação Django padrão (WSGI) e precisa de um PostgreSQL. Nada aqui depende de um provedor específico.

## Variáveis de ambiente
| Variável | Obrigatória | Uso |
|---|---|---|
| `DJANGO_SECRET_KEY` | sim | Chave secreta do Django (gere uma longa e aleatória) |
| `DATABASE_URL` | sim* | `postgresql://usuario:senha@host:5432/banco`. *Alternativa: `DB_ENGINE`, `DB_NAME`, `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD` |
| `HARDWARE_API_KEY` | sim | Chave compartilhada do terminal de reconhecimento facial (batida de ponto) |
| `HARDWARE_SERVICE_TOKEN` | recomendado | Token (até 40 caracteres) da conta de serviço do terminal; sem ele, um token é gerado |
| `FRONTEND_URL` | sim | Endereço do painel, usado no link de primeiro acesso |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL` | sim | SMTP para o e-mail de primeiro acesso |

## Subir
```bash
pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate            # também cria a conta de serviço do terminal
gunicorn cheguei.wsgi:application --bind 0.0.0.0:8000
```
Coloque um proxy reverso com HTTPS (nginx, Traefik etc.) na frente. Os arquivos estáticos já são servidos pelo próprio app (WhiteNoise).

## Dados de demonstração (opcional)
```bash
DEMO_ADMIN_PASSWORD='<senha>' DEMO_EMPLOYEE_PASSWORD='<senha>' python manage.py seed_demo
```
Cria o usuário `admin`, uma empresa, os funcionários `maria` e `joao`, uma jornada 5x2 e batidas de exemplo. Idempotente. Escolha as senhas e não as publique no repositório. Em produção, crie o administrador real com `python manage.py createsuperuser`.

## Terminal facial
No terminal, defina `HARDWARE_SERVICE_TOKEN` (igual ao da API), `HARDWARE_API_KEY` e a URL da API em `utils/defaults_vars.py`. Sem o token a API responde 401.

## Clientes
- **Painel web:** `API_URL=https://<api> npm run build` e sirva `dist/cheguei/browser` com fallback para `index.html`.
- **App mobile:** `flutter build apk --release --dart-define=API_BASE_URL=https://<api>/api`
- **Landing page (`lp`):** estática; o formulário envia para `/api/public/lead/` (proxy para a API, como no `nginx.conf.template`).

## E-mail em testes
Para testar sem enviar de verdade, use o Mailpit: `docker run -d --name cheguei-mailpit -p 1025:1025 -p 8025:8025 axllent/mailpit`, com `EMAIL_HOST=127.0.0.1` e `EMAIL_PORT=1025`; os e-mails aparecem em http://localhost:8025.
