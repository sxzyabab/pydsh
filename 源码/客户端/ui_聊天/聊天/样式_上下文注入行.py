'上下文注入行的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='context-injection'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
/* Figma 10:2482: 24px Tool calls header, 4px gap, 141px code block cap.
   SystemPromptRow reuses this sheet so both disclosures share one body. */
{前缀}.root{{ {样式({
    '最小宽度':0,
})} }}

{前缀}.root[data-open]{{ {样式({
    '下内边距':f'4{像素}',
})} }}

{前缀}.chevron{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

/* Separator and producer name beside the role title */
{前缀}.sep{{ {样式({
    '弹性':'none','宽度':f'2{像素}','高度':f'2{像素}',
    '外边距':f'0 8{像素}','边框圆角':f'1{像素}',
    '背景':变量('dsw-alias-label-caption'),
})} }}

{前缀}.source{{ {样式({
    '弹性':'none','最小宽度':0,'溢出':'hidden',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '行高':'calc(24px + var(--dsh-content-font-delta, 0px))',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.summary{{ {样式({
    '弹性':'1 1 auto','最小宽度':0,'溢出':'hidden',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '行高':'calc(24px + var(--dsh-content-font-delta, 0px))',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.body{{ {样式({
    '盒模型':'border-box',
    '宽度':'calc(100% - 22px - var(--dsh-content-font-delta, 0px))',
    '最大高度':f'141{像素}',
    '外边距':'4px 0 0 calc(22px + var(--dsh-content-font-delta, 0px))',
    '溢出':'auto',
    '内边距':f'10{像素} 16{像素} 12{像素} 12{像素}',
    '边框':'none',
    '边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-markdown-code-block'),
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体':'400 11px/16px var(--ds-font-family-code)',
})} }}

{前缀}.toolChanges{{ {样式({
    '空白':'nowrap',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'ui-chat-context-injection',
}]
