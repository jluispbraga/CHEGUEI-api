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
