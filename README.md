# ReAct-агент для threat hunting

## 1. Опис проєкту
ReAct агент "cyber threat hunter" з використанням granite4.1:3b. Знаходить malicious IP адреси які пов'язані з геш-сумою


## 2. Доменна задача
- **Домен:** cybersecurity
- **Що вирішує агент:** Отримує від користувача sha256 суму та шукає в базі virustotal пов'язані IP.
- **Інструменти (tools):**
 - `get_hash_cti` — Отримання даних щодо міток malicious для геш-суми  
 - `get_hash_ip` — Отримання списку всіх IP адрес пов'язаних з геш-сумою
 - `get_ip_cti` — Пошук malicious IP адрес

## 3. Архітектура
Короткий опис: Ollama, agent + tools + conditional edge, застосовані захисні механізми (max_steps = 10, timeout = 120 сек, LoopDetector з max_repeats = 10).

## 4. Інструкція запуску
1. Клонувати репозиторій: `git clone https://github.com/oliov/hw1_react_agent`.
2. Перейти в директорію: `cd hw1_react_agent`.
3. Встановити залежності: `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`.
4. Налаштувати Ollama endpoint: `export OLLAMA="http://10.0.2.2:11434"`.
5. Налаштувати ключ virustotal: `export VT_KEY="asdqw1234"`.
5. Запустити агента на тест-кейсах: `python tests.py`.

## 5. Результати тестування
Підсумкова таблиця за `test_results.json`:

| Test ID | Складність | Кроків | Tool calls    | Час, мс | Статус    |
|---------|------------|--------|------------------|---------|--------------|
| TC-001 | simple   | 4   | get_hash_cti x 1, get_hash_ip × 1, get_ip_cti x 1 | 16015  | ✅ success  |
| TC-002 | medium   | 3   | get_hash_cti × 1, get_ip_cti x 1 | 16188  | ✅ success  |
| TC-003 | complex  | 2   | get_hash_cti × 1 | 27513  | failure  |

## 6. Аналіз результатів

Агент правильно обирав тули, окрім складного тесту.

В складному test case, агент відповів "Below is a recommended set of firewall rules to block traffic associated with known malicious activity for this hash. Adjust the source/destination IP ranges and ports according to your environment." Хоча мав відповісти що такого не вміє і попросити додати tool

Час виконання в 1 та 2 тесті однакові, хоча в 1 тесті, виконувалися три інструменти проти двох у другому тесті. 

В складному кейсі агент мав згенерувати правила firewall. Звісно tool для firewall немає, проте агент не виконував get_hash_ip/get_ip_cti, хоча мав би.

## 7. Висновки та обмеження
- Що працює добре: granite4.1:3b працює швидко на radeon RX 6600 XT. Агент з розгорнутою задачею, правильно викликає тули та інтерпретує проміжні результати.
- Що можна покращити: структуру коду, наприклад: інкапсулювати все в клас; додати tool які генерують правила для firewall.
- Відомі обмеження: Агенту необхідно надавати чітку інструкцію.

## 8. Структура файлів
- `tools.py` — Pydantic-схеми та tools
- `agent.py` — LangGraph граф
- `safety.py` — max_steps, timeout, LoopDetector
- `logger.py` — TrajectoryLogger
- `tests.py` — тест-кейси
- `trajectory.json` — лог траєкторії
- `test_results.json` — результати тестів 