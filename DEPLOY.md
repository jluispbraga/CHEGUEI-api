# Publicar a API de graça (Render + Neon)

## 1. Banco de dados no Neon
1. Crie uma conta em https://neon.tech (login com GitHub) e um projeto novo.
2. Copie a **connection string** (`postgresql://usuario:senha@host/db?sslmode=require`). Ela será a `DATABASE_URL`.

## 2. API no Render
1. Crie uma conta em https://render.com (login com GitHub).
2. **New → Blueprint**, escolha o repositório `CHEGUEI-api` e a branch com o `render.yaml`.
3. Quando pedir, preencha `DATABASE_URL` com a string do Neon. `DJANGO_SECRET_KEY` e `HARDWARE_API_KEY` são geradas sozinhas.
4. Aguarde o deploy. O build já roda `collectstatic` e `migrate`.
5. A API fica em `https://cheguei-api.onrender.com` (o nome pode variar). No plano gratuito ela dorme após ~15 min sem uso; a primeira chamada demora cerca de 50 s. **Abra a API uns minutos antes de gravar o vídeo.**

## 3. Dados de demonstração
No Render, abra a aba **Shell** do serviço (ou rode localmente apontando para a `DATABASE_URL`) e execute:

```bash
DEMO_ADMIN_PASSWORD='<senha-do-admin>' DEMO_EMPLOYEE_PASSWORD='<senha-dos-funcionarios>' python manage.py seed_demo
```

Cria o usuário `admin`, a empresa "Empresa Demonstração", os funcionários `maria` e `joao`, uma jornada 5x2 e as batidas dos últimos dias úteis. Pode rodar de novo sem duplicar. **Escolha as senhas você mesmo e não as publique no repositório.**

## 4. Clientes
- **Painel web (Vercel):** defina a variável `API_URL` com o endereço da API (veja o README do painel).
- **App mobile:** `flutter build apk --release --dart-define=API_BASE_URL=https://<sua-api>/api`
- **Landing page:** em `lp/app.js`/`index.html`, o `data-endpoint` do formulário deve apontar para `https://<sua-api>/api/public/lead/`.

## E-mail (link de primeiro acesso)
Variáveis lidas pela API: `EMAIL_BACKEND` (padrão SMTP), `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` e `DEFAULT_FROM_EMAIL`.

- **Teste local com Mailpit** (não envia para fora; mostra os e-mails em http://localhost:8025):
  `docker run -d --name cheguei-mailpit -p 1025:1025 -p 8025:8025 axllent/mailpit`
  e, no ambiente da API: `EMAIL_HOST=127.0.0.1`, `EMAIL_PORT=1025`.
- **Gmail:** `EMAIL_HOST=smtp.gmail.com`, `EMAIL_PORT=587`, `EMAIL_USE_TLS=true`, usuário e **senha de app** (nunca no repositório).
