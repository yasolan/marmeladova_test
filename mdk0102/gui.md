# GUI — Калькулятор кредитования

```mermaid
%%{init: {"theme": "base", "themeVariables": {"primaryColor": "#2B6CB0", "primaryTextColor": "#fff", "primaryBorderColor": "#1A365D", "lineColor": "#4A5568", "secondaryColor": "#E2E8F0", "tertiaryColor": "#F0F0F0", "fontFamily": "Segoe UI, Arial, sans-serif"}}}%%
flowchart TB
  subgraph WIN["Калькулятор кредитования"]
    direction TB

    TITLE["Калькулятор кредитования"]

    subgraph INPUTS["Ввод данных"]
      direction TB
      R1["Label: Сумма кредита, руб.  →  Entry"]
      R2["Label: Срок, мес.  →  Entry"]
      R3["Label: Ставка, % годовых  →  Entry"]
    end

    subgraph MODE["Тип платежа — Radiobutton"]
      direction LR
      A["● Аннуитетный"]
      D["○ Дифференцированный"]
    end

    subgraph BTNS["Кнопки — Button"]
      direction LR
      B1["Рассчитать"]
      B2["Очистить"]
      B3["Справка"]
    end

    subgraph OUT["Результаты — Label"]
      direction TB
      O1["Ежемесячный платёж: —"]
      O2["Общая сумма выплат: —"]
      O3["Переплата: —"]
    end
  end

  TITLE --> INPUTS --> MODE --> BTNS --> OUT

  B1 -.->|валидация + расчёт| OUT
  B2 -.->|сброс| INPUTS
  B3 -.->|messagebox| HELP["Справка: формулы и диапазоны"]

  classDef window fill:#F0F0F0,stroke:#2B6CB0,stroke-width:2px,color:#1A202C
  classDef title fill:#2B6CB0,stroke:#1A365D,color:#FFFFFF
  classDef input fill:#FFFFFF,stroke:#A0AEC0,color:#1A202C
  classDef mode fill:#EBF8FF,stroke:#3182CE,color:#1A202C
  classDef btn fill:#2B6CB0,stroke:#1A365D,color:#FFFFFF
  classDef out fill:#EDF2F7,stroke:#718096,color:#1A202C
  classDef help fill:#FEFCBF,stroke:#D69E2E,color:#1A202C

  class WIN window
  class TITLE title
  class R1,R2,R3 input
  class A,D mode
  class B1,B2,B3 btn
  class O1,O2,O3 out
  class HELP help
```

## Элементы

| Виджет | Назначение |
|--------|------------|
| Entry × 3 | сумма, срок, ставка |
| Radiobutton × 2 | аннуитетный / дифференцированный |
| Button × 3 | Рассчитать, Очистить, Справка |
| Label × 3+ | подписи и результаты |
