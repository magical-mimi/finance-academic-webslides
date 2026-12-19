"""English interface for the shipped templates. Never translate the author's text."""
import re

LABELS = {
    '教学演示':'Academic presentation', '上一页':'Previous', '下一页':'Next',
    '选择配色':'Choose a theme', '黛蓝':'Blue', '松绿':'Pine', '赭石':'Clay', '夜读':'Night',
    '取消':'Cancel', '编辑文字':'Edit text', '完成编辑':'Done', '导出网页':'Save HTML',
    '配色':'Theme', '退出全屏':'Exit full screen', '全屏':'Full screen',
    '在打印窗口选择存储为 PDF，导出全部页面':'Choose Save as PDF in the print dialog to export all slides',
    '导出为 PDF':'Export PDF', '查看原图':'Enlarge image',
    '请启用 JavaScript 查看课件。':'Enable JavaScript to view these slides.',
    '本页超出画面，请拆页':'Split this slide to fit the screen.',
    '已切换为':'Theme changed to ', '浏览器未允许全屏':'Full screen is unavailable.',
    '第 ':'Slide ', ' 页超出画面，请拆页后导出':' is too full. Split it before exporting.',
    '未能导出，请检查浏览器打印权限或图片':'Check print permissions and image files, then try again.',
    '文字过长，已撤回本次输入':'This edit did not fit and was undone.',
    '（修订）.html':' (revised).html', '已请求下载':'Download requested.',
}
_ENGLISH = re.compile('|'.join(map(re.escape, sorted(LABELS, key=len, reverse=True))))


def interface(template, en):
    if not en:
        return template
    return _ENGLISH.sub(lambda match: LABELS[match.group()], template.replace('lang="zh-CN"', 'lang="en"'))


def slide_date(when, en):
    if not en:
        return '汇报日期', f'{when.year} 年 {when.month} 月 {when.day} 日'
    months = 'January February March April May June July August September October November December'.split()
    return 'Presented on', f'{months[when.month-1]} {when.day}, {when.year}'
