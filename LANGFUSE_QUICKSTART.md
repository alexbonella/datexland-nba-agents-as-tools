# Langfuse Quickstart — NBA Agents as Tools

## 1. Crear cuenta (1 minuto)

1. Ve a https://cloud.langfuse.com/auth/sign-up
2. Regístrate con email y contraseña (o Google/GitHub)
3. Confirma tu email si es necesario

## 2. Obtener las claves API (2 minutos)

1. Entra a tu dashboard: https://cloud.langfuse.com
2. Haz clic en **Settings** (esquina inferior izquierda)
3. Abre la pestaña **API Keys**
4. Copia:
   - **Public Key** → `LANGFUSE_PUBLIC_KEY`
   - **Secret Key** → `LANGFUSE_SECRET_KEY`

## 3. Configurar `.env` local (1 minuto)

```bash
# En la raíz del repo
cat > .env << 'EOF'
AWS_REGION=us-east-1

LANGFUSE_PUBLIC_KEY=pk_xxxx...
LANGFUSE_SECRET_KEY=sk_xxxx...
LANGFUSE_HOST=https://cloud.langfuse.com

NBA_AGENT_DATA_SOURCE=nba_api
NBA_AGENT_FAILURE_MODE=none
EOF
```

Reemplaza `pk_xxxx` y `sk_xxxx` con tus claves reales.

## 4. Ejecutar la app de demostración

```bash
source .venv/bin/activate
python3 -m src.main
```

Verás en terminal:
- 3 preguntas corriendo por el Supervisor
- Cada una se delega a un specialist
- Latencias de cada call

## 5. Ver los traces en Langfuse (en vivo)

1. Abre https://cloud.langfuse.com en otra ventana
2. Haz clic en **Traces** (panel izquierdo)
3. Verás cada invocación del Supervisor como un árbol:

```
Supervisor (top-level span)
  ├─ games_agent (tool call, si aplica)
  │  ├─ get_games / get_games_range (tool call dentro del agent)
  │  └─ nba_api call (latency, tokens)
  ├─ stats_agent (tool call, si aplica)
  │  └─ ...
  └─ ...
```

Cada span muestra:
- **Latency** (ms)
- **Input tokens** / **Output tokens** (si Bedrock fue llamado)
- **Status** (success/error)
- **Atributos** (`agent.name`, `tool.name`, etc.)

## 6. Qué esperar ver

### Por pregunta:
- **1 trace** = 1 invocación del Supervisor
- **N spans anidados** = Supervisor → specialist → tools → model

### Ejemplo: "What games were played on 2026-10-04?"
```
Trace ID: xxxxx | Duration: 2.345s | Status: success

[Supervisor] → delegates to games_agent
  [games_agent] → runs with query
    [get_games] → calls nba_api
      [Bedrock invoke] → Claude Haiku processes "What games were played..."
        Input: 4,892 tokens | Output: 234 tokens | Latency: 1.2s
      [nba_api call] → Stats.nba.com responds
        Latency: 456ms | Status: 200 OK
    [return] → 8 games for 2026-10-04
  [return] → Supervisor summarizes and returns final answer
```

## 7. Edgecases: Entrada ambigua

Ejecuta el routing_suite para ver cómo se comporta con entradas vagas:

```bash
python3 -m eval.routing_suite
```

Genera un archivo en `eval/results/YYYYMMDDTHHMMSSZ.md` con:
- 8 casos de test
- 2 de ellos son intencionalmente vagas (`"stats"`, `"Envíalo"`)
- Tabla de pass/fail mostrando si el Supervisor pidió contexto en lugar de adivinar

## Checklist antes de probar

- [ ] Cuenta en Langfuse Cloud creada
- [ ] Keys copiadas a `.env`
- [ ] `.venv` activado
- [ ] `requirements.txt` instalado
- [ ] Langfuse URL abierto en otra ventana
- [ ] Listo: `python3 -m src.main`

## Troubleshooting

**Q: Ejecuté `python3 -m src.main` pero no aparece nada en Langfuse**
- Verifica que `LANGFUSE_PUBLIC_KEY` y `LANGFUSE_SECRET_KEY` estén en `.env` (sin espacios, valores correctos)
- Revisa la consola — si ves errores de conexión, el `.env` no se cargó o las keys son inválidas
- Langfuse envía los traces asincronamente, puede tardar 5-10 segundos en aparecer

**Q: Veo un error "LANGFUSE_PUBLIC_KEY not found"**
- Asegúrate de que `.env` está en la raíz del repo (donde README.md)
- Verifica que la línea sea exacta: `LANGFUSE_PUBLIC_KEY=pk_...` (sin comillas extras)

**Q: ¿Se pueden ver los traces sin poner las keys?**
- Sí — `src/main.py` tiene flag de "observability disabled" y sigue funcionando
- Pero no verás nada en Langfuse (es el demo sin las traces)

## Siguiente paso

Una vez que ves los traces en Langfuse:
1. Haz clic en uno de los spans de un specialist
2. Expande **Input** y **Output** para ver qué recibió exactamente el Bedrock
3. Mira **Latency** por nivel (Supervisor vs. specialist vs. model)
4. Revisa **eval/routing_suite.py** para ver si la delegación fue correcta

Eso es todo lo que necesitas para empezar.
