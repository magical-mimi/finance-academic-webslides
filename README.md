# Finance - Academic-webslides

我把在中国一级市场多年撰写商业计划书的经验用在了学术汇报上。每页先讲清一个问题，再把原图、公式和关键数字放在一起，方便听众核对结论。

这个 Codex Skill 能把论文 PDF、PPT 或讲义做成中英文课件。每个语言版本都是一个可离线打开的 16∶9 网页。用方向键翻页，点击原图查看细节，或从底栏导出整套 PDF。

I built this Codex skill for economics and finance seminars, drawing on years of writing business plans for companies raising capital in China. Each slide pairs a claim with the figure, equation or estimate an audience needs to assess it.

Start with a paper, a PowerPoint deck or lecture notes. The skill produces a standalone 16:9 HTML file in Chinese or English. Use the arrow keys to present, click a figure to enlarge it, or export the deck as a PDF from the footer.

## 两页案例 · Two-slide demo

Chetty 等人研究了美国不同邮区的跨阶层友谊和收入流动。中英文版使用同一张原图、同一组数据和相同的比较口径。

Chetty and coauthors compare U.S. ZIP codes to study how friendships across class lines relate to upward mobility. Both versions use the original figure and the same income-rank comparison.

### 中文版 · 跨阶层的友谊与向上流动

[中文网页](examples/social-capital/slides.html) · [中文源稿](examples/social-capital/lesson.json)

![中文版第 1 页。跨阶层的友谊与向上流动，含论文原题、作者和汇报日期。](examples/social-capital/cover.png)

![中文版第 2 页。图 6 展示美国邮区的经济连接度和收入流动，并解释成年收入排名相差约 11 个百分位点的比较。](examples/social-capital/evidence.png)

### English · Cross-class friendships and upward mobility

[English slides](examples/social-capital/slides-en.html) · [English source](examples/social-capital/lesson-en.json)

![English slide 1. Cross-class friendships and upward mobility, with the original paper title, authors and presentation date.](examples/social-capital/cover-en.png)

![English slide 2. Figure 6 and the 11-percentile-point difference in mean adult income rank between ZIP codes at the 90th and 10th percentiles of economic connectedness.](examples/social-capital/evidence-en.png)

下载 HTML 后用电脑浏览器打开。按 **→** 翻页，点击图表放大，按 **Esc** 返回。底栏可换色、编辑文字和导出 PDF。

Download either HTML file and open it in a desktop browser. Press **→** to advance, click the chart to enlarge it and press **Esc** to return. The footer lets you change the theme, edit text and export a PDF.

## 试用 · Try it

低密度版每页集中讲一个问题，中密度版适合并排比较多个结果。未指定密度时，Skill 会先询问。

Choose low density to explain one comparison at a time or medium density to compare several results side by side. The skill asks for a preference if you omit it.

> 用 `$finance-academic-webslides` 把这篇论文做成两页低密度中文课件。第一页放标题和汇报日期。第二页保留一幅原图，用算例讲清指标，再解释主要发现。

> Use `$finance-academic-webslides` to make two low-density slides in English. Put the title and presentation date on the cover. On the second slide, keep one original figure, explain the measure with a worked example and interpret the main comparison.

## 图源 · Attribution

Raj Chetty et al. (2022). [Social capital I: measurement and associations with economic mobility](https://doi.org/10.1038/s41586-022-04996-4). *Nature* 608, 108–121. [Figure 6](https://www.nature.com/articles/s41586-022-04996-4/figures/6) © The Author(s) 2022, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

图 6 从[论文第 119 页](https://www.nature.com/articles/s41586-022-04996-4.pdf#page=12)截取并转为 PNG，保留原始坐标、颜色和图例。相关系数 0.69 和约 11 个百分位点的差距来自[第 115 页的邮区分析](https://www.nature.com/articles/s41586-022-04996-4.pdf#page=8)。40% 是课堂算例的假设值。

Figure 6 was cropped from [page 119](https://www.nature.com/articles/s41586-022-04996-4.pdf#page=12) and rendered as a PNG with the original axes, colors and legend. The correlation of 0.69 and the gap of about 11 percentile points come from the [ZIP code analysis on page 115](https://www.nature.com/articles/s41586-022-04996-4.pdf#page=8). The 40% share is an illustrative input.
