# Validando tu Supervisor en Langfuse

Cuando corres `python3 -m src.main` o `python3 -m eval.routing_suite`, **esto es lo que verificas en Langfuse**:

## 1. ¿Delegó al agente correcto?

**En terminal:**
```
Delegated to: ['games_agent']  ← Esto es tu respuesta inmediata
```

**En Langfuse (confirmación visual):**
1. Haz clic en **Traces** 
2. Busca la trace más reciente (timestamp más nuevo)
3. Expande el árbol — deberías ver:
   ```
   Supervisor (root span)
   └─ games_agent (tool call)
      └─ get_games (tool call)
   ```

**Si ves esto:** ✅ Delegación correcta

---

## 2. ¿Las respuestas son útiles?

**Pregunta:** "What games were played in the NBA on 2026-12-13?"

**Respuesta esperada:** ✅ Lista con 6 juegos, fechas, scores, equipos
**Respuesta mala:** ❌ "I don't know" o scores fabricados

**En Langfuse:** Haz clic en el span de `get_games` → **Input** y **Output**:
- **Input:** `{"date": "2026-12-13"}` ← Parámetro correcto
- **Output:** 6 games con estructura válida ← Datos reales

---

## 3. ¿Cuál es el costo real?

**En terminal verás:**
```
- games_agent: 2510.4ms, success=True
- stats_agent: 4810.2ms, success=True  
- news_agent: 4724.8ms, success=True
```

**En Langfuse (costo en tokens):**
1. Haz clic en la trace
2. Mira el span de **Bedrock invoke** (el más profundo)
3. Verás:
   - **Input tokens:** ~4,900 (el prompt + tools schemas)
   - **Output tokens:** ~200-500 (la respuesta)
   - **Cost:** $0.0025 aprox por pregunta (Haiku es barato)

**Fórmula:**
```
Cost per question = (input_tokens × $0.25/1M) + (output_tokens × $1.25/1M)
Cost per session = costo_supervisor + sum(costo_por_specialist)
```

---

## 4. Tres métricas que IMPORTAN

### A. Routing Correctness (¿delegó bien?)

**¿El Supervisor eligió el agente correcto para la pregunta?**

```
Expected    | Actual        | Correct?
------------|---------------|----------
games_agent | games_agent   | ✅
stats_agent | stats_agent   | ✅
news_agent  | news_agent    | ✅
```

**De dónde sale esto:**
- Terminal: `Delegated to: [...]`
- Langfuse: Expandir el árbol de spans

### B. Latency (¿qué tan rápido?)

```
- Supervisor decision: ~200ms
- Specialist execution: ~2500-4800ms (por nba_api/RSS calls)
- Total: ~3-5 segundos por pregunta
```

**En Langfuse:** Cada span muestra **Duration**
- Si ves >10s → algo está lento (retries, timeouts)
- Si ves <1s → parece que no llegó a Bedrock (posible bug)

### C. Success Rate (¿cuántas fallan?)

```
✅ games_agent: 1/1 exitoso
✅ stats_agent: 1/1 exitoso
✅ news_agent: 1/1 exitoso

Tasa: 100% (perfecto)
```

**En Langfuse:** Si ves un span **rojo** = error
- Mirar el `error` field para ver qué pasó

---

## 5. El Checklist Rápido (3 pasos)

Después de cada run, **en 1 minuto**:

1. **Terminal output** — Verifica `Delegated to` lista el agente correcto
2. **Langfuse Traces tab** — Abre la trace, expande, verifica que el árbol muestra Supervisor → specialist → tools
3. **Cost eyeball** — Mira el span de Bedrock invoke, verifica input/output tokens son razonables

Si los 3 ✅ → **Tu Supervisor está funcionando.**

---

## 6. Validación Reproducible: `eval/routing_suite.py`

Para **probar con casos etiquetados** (¿qué debería haber delegado a dónde?):

```bash
python3 -m eval.routing_suite
```

Genera un archivo `eval/results/YYYYMMDDTHHMMSSZ.md`:

```markdown
# Routing suite — 20261215T193000Z

8/8 correctly delegated.

| Question | Expected | Delegated to | Correct | Latency |
|---|---|---|---|---|
| What games were... | games_agent | games_agent | ✅ | 2510.4ms |
| Compare Curry... | stats_agent | stats_agent | ✅ | 4810.2ms |
| Latest NBA news | news_agent | news_agent | ✅ | 4724.8ms |
| stats | (none) | (none) | ✅ | 234.1ms |
```

**8/8 significa 100% — tu Supervisor está aprendiendo.**

---

## 7. Cómo Leer un Trace en Langfuse (10 segundos)

1. Abre https://cloud.langfuse.com
2. **Traces** (panel izquierdo)
3. Haz clic en la trace más reciente
4. **Expande el árbol** (clic en los `>` a la izquierda)
5. Deberías ver:
   ```
   Supervisor (started, duration 3.5s)
     └─ games_agent (started, duration 2.5s)
        ├─ get_games (started, duration 1.2s)
        └─ bedrock invoke (started, duration 1.1s)
   ```

6. **Haz clic en cualquier span** para ver:
   - **Input** — qué recibió
   - **Output** — qué devolvió
   - **Duration** — cuánto tardó
   - **Tokens** (si es Bedrock) — input/output count

---

## El Punto

**Tu Supervisor funciona bien si:**

✅ Pregunta clara → delega al specialist correcto
✅ Specialist recibe parámetros válidos
✅ Specialist devuelve datos reales (no fabricados)
✅ Latencia <5s (tiempo Bedrock + tiempo nba_api)
✅ Costo ~$0.002-0.004 por pregunta

**Si algo falla:**
- Routing incorrecto → revisar system prompt del Supervisor
- Respuesta mala → revisar tools (games.py, stats.py, news.py)
- Latencia alta → revisar retries, timeouts
- Costo alto → revisar token count (posible prompt bloat)

Cada una de estas cosas **la ves en Langfuse**.
