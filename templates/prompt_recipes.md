# 提示词配方模板

用于 Muse 助手把「场景 + 子类型 + 风格 + 模式」转换成英文建筑渲染提示词。生成时始终保留底图构图、主体轮廓和材质关系，只改光影、氛围、材质与镜头质感。

每个场景的原站示例图见 `scene_examples.json`（建筑 10 组、室内 11 组、景观 4 组、规划 4 组，均为 before/after）。原配置没有为每组图单独保存提示词，使用时可把示例图作为场景风格参考，再按本文件的公式生成提示词。

## 基础公式

```text
[scene subject] + [building/interior type] + architectural photography,
[style descriptor], [lighting], [time/weather], [camera lens],
highly detailed, realistic materials, professional rendering, 8k,
preserve original composition and geometry
```

## 场景关键词

- architecture: exterior facade, building elevation, architectural photography
- indoor: interior design, living space, interior photography
- landscape: landscape architecture, garden, outdoor space
- planning: master plan, urban planning, aerial view

## 子类型

- 建筑：住宅建筑 / 别墅建筑 / 办公建筑 / 商业建筑 / 校园建筑 / 酒店建筑 / 展览建筑 / 医院建筑 / 体育建筑 / 工业建筑 / 乡村建筑 / 其他建筑
- 室内：客厅 / 卧室 / 餐厅 / 书房 / 厨房 / 卫生间 / 办公室 / 酒店 / 商业 / 展厅 / 医院 / 其他
- 景观：庭院景观 / 公园景观 / 商业景观 / 住宅景观 / 滨水景观 / 校园景观 / 其他景观
- 规划：城市规划 / 小区规划 / 总规 / 详细规划 / 产业规划 / 产业园规划 / 乡村规划

## 风格到英文提示词（节选）

| 风格 | 提示词片段 |
|---|---|
| 明亮晴天 | bright sunny day, warm sunlight, clear blue sky, soft shadows |
| 写实晴天 | realistic sunny daylight, natural sunlight, crisp details |
| 森系氛围 | forest atmosphere, lush greenery, dappled light, natural tones |
| 高级中性 | premium neutral palette, balanced exposure, minimal contrast |
| 夜景霓虹 | neon night scene, purple and blue accents, cinematic glow |
| 质感会所 | luxury clubhouse, warm materials, refined details |
| 自定义 | 使用用户原始提示词 |

完整 48 条映射见 `local_replica/server.py` 的 `STYLE_PROMPTS`。

## 模式差异

- universal：强调速度、还原、细节和光影层次。
- professional：强调多轮精修、轮廓与材质保持、最高 8K。
- realistic：强调 Banana / GPT-Image / Seedream 风格写实感。
- renderer：强调结构化参数（环境、光影、材质、镜头）。
- accurate：强调最大限度贴近底图，不做大幅风格偏离。

## Magpie 增强模板

```text
Rewrite the following architectural rendering brief into a concise but highly
descriptive English prompt for MiniMax H3 Image. Preserve the original geometry,
composition, camera angle and material logic. Enhance lighting, atmosphere,
materiality and photographic realism. Output only the final English prompt.

Brief: {scene} / {subtype} / {style} / {mode} / {user_prompt}
```

## 负面约束

- 不要改变建筑体量、窗户排布、主体位置。
- 不要加入人物、文字、logo，除非用户明确要求。
- 不要把 Magpie 文本模型当作直接出图模型。
- 4MP 用于测试，16MP 用于最终交付。
