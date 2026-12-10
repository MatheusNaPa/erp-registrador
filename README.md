# erp-registrador

Sistema de logística de pedidos: do pedido aprovado para faturamento até o envio ao cliente.

> **Aviso:** esta é uma **versão de portfólio**, recriada do zero para demonstração, com
> **dados 100% fictícios**. Não contém código, dados, telas, clientes ou regras internas
> de nenhuma empresa. Ela representa, de forma simplificada, um tipo de sistema interno
> de logística.

## O problema

Quando um pedido é aprovado para faturamento, ele ainda não pode ser faturado direto:
primeiro os produtos precisam ser **separados**, depois **conferidos** item a item para
garantir que o que foi separado converge com o que foi pedido. Só então o pedido é
liberado para faturar e seguir para envio (Correios, transportadora ou motoboy).
Sem um sistema, o vendedor não sabe em que fase o pedido está para atualizar o cliente,
e o gestor não enxerga gargalos nem erros de processo (falta de peça, produto quebrado).

## Funcionalidades (nesta demo)

- **Fluxo de status do pedido:** aprovado → em separação → em conferência → liberado
  para faturamento → faturado → enviado, com histórico de movimentações.
- **Separação:** registro das quantidades separadas por item.
- **Conferência item a item:** o pedido só é liberado para faturamento quando as
  quantidades separadas convergem com as pedidas e todos os itens estão conferidos.
- **Erros de processo:** registro de falta de peça, produto quebrado e divergências,
  com acompanhamento e resolução pelo gestor.
- **Visão do vendedor:** cada vendedor vê apenas os próprios pedidos e a fase atual,
  para atualizar o cliente.
- **Painel do gestor:** resumo por status, erros abertos, criação de login de usuário
  e alteração de cargo/função.
- **Cargos:** vendedor, separador, conferente e gestor, cada um com suas ações no fluxo.
- **Expedição (simplificado):** método de envio (Correios, transportadora, motoboy),
  volumes e peso.
- **Pagamento/cobrança (simplificado):** status do comprovante de pagamento por pedido.
- **Relatórios:** pedidos por status, erros por tipo, aguardando faturar e exportação CSV.
- **Notificações:** caixa de entrada (inbox) por usuário.
- **Autenticação** com login do Django.

## Módulos do sistema representado

O sistema interno que inspirou esta versão é maior. De forma genérica, ele envolve:

- **Filas de separação** (aguardando / em separação, atribuição em lote, uso em tablet
  e leitura/bipagem de código);
- **Conferência item a item** e tratamento de **falhas de separação/conferência**,
  com correção de erros/estoque e auditoria das correções;
- **Expedição** (recepção, pendentes de faturar, pesagem e análise de pesagem,
  volumes com bipagem, etiqueta de entrega e DANFE simplificada);
- **Canais de envio** (Correios/Sedex, transportadora, motoboy/motorista, entrega ao
  cliente com foto/assinatura e painel do motorista);
- **Comprovante de pagamento e cobrança** (upload, confirmação/recusa, aguardar
  cobrança, retirada paga);
- **Relatórios** (separação, aguardando faturar, produtividade, exportação);
- **Notificações em tempo real** com preferências e inbox;
- **Gestão de funcionários/usuários e cargos** e **painel de saúde/admin**.

Esta demo simplifica integrações e mantém o núcleo rodável e coerente; a estrutura
(apps Django + fluxo de status em `pedidos/workflow.py`) foi pensada para crescer
módulo a módulo.

## Arquitetura

| | Sistema representado (genérico) | Esta demo |
|---|---|---|
| Backend | Django 5.2 + Django REST Framework | Django 5.2 |
| Banco | SQL Server (mssql/pyodbc) | SQLite |
| Tempo real / tarefas | Channels, Celery e Redis | Inbox simples, sem filas |
| Frontend | Tailwind CSS, HTMX e JavaScript | Tailwind via CDN + HTML |
| Documentos | xhtml2pdf / PyMuPDF (etiquetas, DANFE) | Exportação CSV |

## Como rodar

Pré-requisito: Python 3.11+.

```bash
git clone <url-do-repositorio>
cd erp-registrador
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo       # cria usuários e pedidos fictícios
python manage.py runserver
```

Acesse <http://127.0.0.1:8000/>.

### Usuários de demonstração (fictícios)

| Usuário | Cargo | Senha |
|---|---|---|
| `gestor` | Gestor | `demo12345` |
| `vendedor` | Vendedor | `demo12345` |
| `separador` | Separador | `demo12345` |
| `conferente` | Conferente | `demo12345` |

> Senhas apenas para demonstração local. A `SECRET_KEY` padrão é de desenvolvimento;
> defina `DJANGO_SECRET_KEY` no ambiente para qualquer uso além da demo.

## Testes

```bash
python manage.py check
python manage.py test
```

## Estrutura

```
erp-registrador/
├── config/                  # settings, urls, wsgi/asgi
├── pedidos/                 # app principal
│   ├── models.py            # Pedido, ItemPedido, ErroProcesso, Perfil/cargos...
│   ├── workflow.py          # transições de status (extensível)
│   ├── views.py             # lista, detalhe, painel do gestor, relatórios, inbox
│   ├── forms.py
│   ├── templates/pedidos/
│   └── management/commands/seed_demo.py
├── templates/               # base + login
├── requirements.txt
└── README.md
```
