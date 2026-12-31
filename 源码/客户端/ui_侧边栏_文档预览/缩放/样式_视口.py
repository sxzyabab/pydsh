'视口的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量

__all__=['样式模块','所有样式']

样式模块='zoom-viewport'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.frame{{ {样式({
    '定位':'relative','高度':'100%','最小高度':0,'溢出':'hidden',
})} }}

{前缀}.scrollport{{ {样式({
    '高度':'100%','溢出':'auto',
})} }}

{前缀}.surface{{ {样式({
    '最大宽度':'none',
})} }}

{前缀}.revealZone{{ {样式({
    '定位':'absolute','内嵌':'auto 0 0',
    '高度':变量('document-zoom-reveal-height'),
    '指针事件':'none',
})} }}

{前缀}.frame[data-document-zoom-mode="fit-width"] .surface{{ {样式({
    '宽度':'min(var(--document-zoom-width), 100%)',
})} }}

{前缀}.frame[data-document-zoom-mode="fixed"] .surface{{ {样式({
    '宽度':'calc(var(--document-zoom-width) * var(--document-zoom))',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'缩放视口样式',
}]
