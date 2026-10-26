# CHEGUEI API Backend (`CHEGUEI-api`)

Serviço REST API backend central do ecossistema **CHEGUEI**, responsável pela gestão de empresas, colaboradores, jornadas de trabalho, espelhos de ponto, sincronização de biometria facial e controle de acesso multi-tenant.

---

## 📌 Visão Geral

O **CHEGUEI-api** atua como a espinha dorsal de dados e regras de negócio para todas as plataformas clientes do ecossistema:
- **`CHEGUEI-mobile`**: Aplicativo móvel (Flutter) para registro e consulta de ponto pelos colaboradores.
- **`CHEGUEI-web`**: Painel administrativo web (Angular) para gestores de RH, relatórios e controle de acesso.
- **`CHEGUEI-hardware`**: Terminal embarcado com visão computacional para relógio de ponto e reconhecimento facial físico.

---

## 🚀 Tecnologias Utilizadas

- **Python 3.12**
- **Django 5.x** & **Django REST Framework (DRF)**
- **SQLite / PostgreSQL** (Banco de dados relacional com transações atômicas)
- **Django CORS Headers** & **Django Filter**
- **Unittest / Django Test Suite**

---

## ✨ Funcionalidades Principais

1. **Isolamento Multi-Tenant**: Validação rigorosa de escopo corporativo/empresa em todos os endpoints HTTP (`core/permissions.py`).
2. **Registro de Ponto (`Beat`) & Jornadas**: Controle de marcadores de ponto (entrada, intervalos, saída) com integridade transacional atômica (`transaction.atomic()`).
3. **Gestão de Colaboradores & Perfis**: Cadastro completo com perfis de acesso, senhas seguras (`pbkdf2_sha256`) e suporte a biometria facial.
4. **Biometria & Encodings Faciais**: Armazenamento e disponibilização de vetores de encoding facial (128 dimensões) para sincronização com o módulo `CHEGUEI-hardware`.
5. **Relatórios & Espelho de Ponto**: Consulta parametrizada de ausências, justificativas e marcações diárias.

---

## 📂 Arquitetura do Projeto

```text
CHEGUEI-api/
├── cheguei/           # Configurações do projeto Django (settings, urls, wsgi)
├── core/              # Módulo core: autenticação, permissões multi-tenant, grupos e empresa
├── beat/              # Módulo de marcação de ponto e jornadas de trabalho
├── registration/      # Módulo de cadastro de funcionários e perfis
├── manage.py          # Script de gerenciamento Django
└── requirements.txt   # Dependências Python
```

---

## ⚙️ Como Configurar e Executar

### Pré-requisitos
- Python 3.12+
- Virtualenv (`venv`)

### Passo a Passo

1. **Acessar a pasta do subprojeto**:
   ```bash
   cd CHEGUEI-api
   ```

2. **Criar e ativar o ambiente virtual**:
   ```bash
   python -m venv .venv
   # Windows (PowerShell):
   .venv\Scripts\Activate.ps1
   # Linux/macOS:
   source .venv/bin/activate
   ```

3. **Instalar dependências**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Definir a chave secreta do Django** (obrigatória; a API não inicia sem ela). Adicione ao arquivo `.conf` local ou às variáveis de ambiente:
   ```bash
   DJANGO_SECRET_KEY=<gere com: python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())">
   ```

5. **Executar migrações do banco de dados**:
   ```bash
   python manage.py migrate
   ```

6. **Criar o primeiro administrador** (nenhum usuário padrão é criado automaticamente):
   ```bash
   python manage.py createsuperuser
   # ou, sem interação (ex.: deploy), lendo a senha do ambiente:
   DJANGO_SUPERUSER_USERNAME=admin DJANGO_SUPERUSER_EMAIL=admin@empresa.com DJANGO_SUPERUSER_PASSWORD=<senha-forte> python manage.py createsuperuser --noinput
   ```

7. **Iniciar o servidor de desenvolvimento**:
   ```bash
   python manage.py runserver 0.0.0.0:8000
   ```

O servidor estará disponível em: `http://127.0.0.1:8000/api/`

### 🔐 Autenticação e conta de serviço do terminal (`CHEGUEI-hardware`)

Todas as rotas exigem autenticação (`DEFAULT_PERMISSION_CLASSES = [IsAuthenticated]`), exceto:

- `POST /api/core/user/login/`
- `POST /api/registration/employee/login/`
- `POST /api/beat/journey_record/beat/` — por `username`, exige o cabeçalho `X-Hardware-Api-Key` igual à variável de ambiente `HARDWARE_API_KEY`.

O terminal de reconhecimento facial lista e cadastra usuários, empresas e funcionários, então precisa de um token DRF (`Authorization: Token <key>`). Crie uma conta de serviço dedicada, sem senha utilizável:

```bash
python manage.py shell -c "from django.contrib.auth import get_user_model; U = get_user_model(); u, _ = U.objects.get_or_create(username='hardware_terminal'); u.set_unusable_password(); u.save()"
```

```bash
python manage.py drf_create_token hardware_terminal
```

Configure a chave impressa como `HARDWARE_SERVICE_TOKEN` no terminal. Para rotacionar, use `python manage.py drf_create_token -r hardware_terminal` (o token antigo deixa de valer imediatamente). A conta não precisa de `is_staff`.

---

## 🧪 Suíte de Testes Automatizados

Em conformidade com a Constituição do Ecossistema (**Princípio III**), todos os endpoints e regras multi-tenant possuem cobertura automatizada.

Para executar a suíte de testes do Django:

```bash
python manage.py test
```

---

## 📜 Conformidade Constitucional

Este projeto segue rigorosamente os diretrizes da [Constituição CHEGUEI](file:///.specify/memory/constitution.md):
- **Isolamento Multi-Tenant**: Filtros e verificação de empresa em todas as rotas.
- **Integridade Transacional**: Bloco `transaction.atomic()` em batidas de ponto e atualização de senha.
- **Auditoria & Segurança**: Senhas criptografadas e validação de hashers padrão Django.