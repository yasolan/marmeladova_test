# GUI — Калькулятор кредитования (ч/б)

```mermaid
%%{init: {"theme": "base", "themeVariables": {"primaryColor": "#000000", "primaryTextColor": "#ffffff", "primaryBorderColor": "#000000", "lineColor": "#000000", "secondaryColor": "#ffffff", "tertiaryColor": "#f0f0f0", "fontFamily": "Arial, sans-serif", "background": "#ffffff", "mainBkg": "#ffffff", "nodeBorder": "#000000", "clusterBkg": "#ffffff", "clusterBorder": "#000000", "titleColor": "#000000", "edgeLabelBackground": "#ffffff"}}}%%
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
  classDef bw fill:#ffffff,stroke:#000000,color:#000000
  classDef inv fill:#000000,stroke:#000000,color:#ffffff
  class WIN,R1,R2,R3,A,D,O1,O2,O3,HELP bw
  class TITLE,B1,B2,B3 inv
```
