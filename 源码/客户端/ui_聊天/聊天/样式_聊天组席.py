'聊天组席的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='chat-group'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({'最小宽度':0})} }}

{前缀}.title{{ {样式({
    '显示':'flex','最大宽度':'100%','交叉轴对齐':'center',
    '间距':f'6{像素}','内边距':0,'边框':0,'背景':'none',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体':'inherit','字号':'var(--dsh-content-font-size, 14px)',
    '文本对齐':'left','光标':'pointer',
    '过渡':f'color {100*毫秒} ease',
})} }}

{前缀}.title:hover{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.leading{{ {样式({
    '定位':'relative','弹性':'none','显示':'inline-flex',
    '交叉轴对齐':'center','主轴对齐':'center',
    '宽度':'calc(16px + var(--dsh-content-font-delta, 0px))',
    '高度':'calc(16px + var(--dsh-content-font-delta, 0px))',
    '颜色':'inherit',
})} }}

{前缀}.leading svg{{ {样式({
    '宽度':'calc(14px + var(--dsh-content-font-delta, 0px))',
    '高度':'calc(14px + var(--dsh-content-font-delta, 0px))',
})} }}

{前缀}.leading svg[width="16"]{{ {样式({
    '宽度':'calc(16px + var(--dsh-content-font-delta, 0px))',
    '高度':'calc(16px + var(--dsh-content-font-delta, 0px))',
})} }}

{前缀}.activityIcon,{前缀}.chevron{{ {样式({
    '定位':'absolute','内嵌':0,'显示':'inline-flex',
    '交叉轴对齐':'center','主轴对齐':'center',
    '过渡':f'opacity {100*毫秒} ease',
})} }}

{前缀}.activityIcon{{ {样式({'不透明度':1})} }}

{前缀}.chevron{{ {样式({'不透明度':0})} }}

{前缀}.title:is(:hover, :focus-visible) {前缀}.activityIcon{{ {样式({'不透明度':0})} }}

{前缀}.title:is(:hover, :focus-visible) {前缀}.chevron{{ {样式({'不透明度':1})} }}

{前缀}.title[aria-expanded="true"] {前缀}.activityIcon{{ {样式({'不透明度':0})} }}

{前缀}.title[aria-expanded="true"] {前缀}.chevron{{ {样式({'不透明度':1})} }}

{前缀}.title[aria-expanded="true"]{{ {样式({
    '下内边距':f'8{像素}',
})} }}

{前缀}.body{{ {样式({
    变量('dsh-chat-flow-gap'):f'6{像素}',
    '最大高度':'min(400px, 50vh)',
    '垂直溢出':'auto','垂直过度滚动':'auto','滚动条槽':'stable',
})} }}

{前缀}.label{{ {样式({
    '最小宽度':0,'溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.fadeTop{{ {样式({
    '遮罩图像':'linear-gradient(to bottom, transparent 0, #000 24px, #000 100%)',
})} }}

{前缀}.fadeBottom{{ {样式({
    '遮罩图像':'linear-gradient(to bottom, #000 0, #000 calc(100% - 24px), transparent 100%)',
})} }}

{前缀}.fadeTop.fadeBottom{{ {样式({
    '遮罩图像':'linear-gradient(to bottom, transparent 0, #000 24px, #000 calc(100% - 24px), transparent 100%)',
})} }}

@media (prefers-reduced-motion: reduce){{
    {前缀}.title,{前缀}.activityIcon,{前缀}.chevron{{ {样式({'过渡':'none'})} }}
}}

{前缀}.content{{ {样式({
    '显示':'flex','弹性方向':'column',
})} }}

{前缀}.content > *{{ {样式({'弹性收缩':0})} }}

{前缀}.content > :not([hidden]):not(:empty) ~ :not([hidden]):not(:empty){{ {样式({
    '上外边距':'var(--dsh-chat-flow-gap, 6px)',
})} }}

{前缀}.expandedBody{{ {样式({
    '最大高度':'none','溢出':'visible','滚动条槽':'auto',
})} }}

:global([data-chat-motion]) {前缀}.content > :not([data-chat-motion]){{ {样式({
    '过渡':f'margin-top {160*毫秒} cubic-bezier(0.4, 0, 0.2, 1)',
})} }}

@media (prefers-reduced-motion: reduce){{
    :global([data-chat-motion]) {前缀}.content > :not([data-chat-motion]){{ {样式({
        '过渡':'none',
    })} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'ui-chat-chat-group',
}]
