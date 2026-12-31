'预设选择钮的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='agent-preset-picker'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
/* The picker root: the menu is absolutely positioned against it. */
{前缀}.pickerRoot{{ {样式({
    '定位':'relative','显示':'inline-flex','交叉轴对齐':'center',
})} }}

{前缀}.seat{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'4{像素}',
    '最小宽度':'0','最大宽度':'min(100%, 240px)','最小高度':f'28{像素}',
    '内边距':f'0 8{像素}','边框':'none','边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent','颜色':变量('dsw-alias-label-primary'),
    '字号':f'13{像素}','行高':f'20{像素}','字重':500,
    '空白':'nowrap','光标':'pointer',
})} }}

{前缀}.seat:not(:disabled):hover,{前缀}.seat[aria-expanded='true']{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.seat:disabled{{ {样式({
    '光标':'default','颜色':变量('dsw-alias-label-quaternary'),
})} }}

{前缀}.seatIcon{{ {样式({
    '弹性':'none','颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.seatLabel{{ {样式({
    '最小宽度':'0','溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.introIcon{{ {样式({
    '动画':f'{样式模块}-seat-icon-in 0.15s cubic-bezier(0.16, 1, 0.3, 1) both',
})} }}

@keyframes {样式模块}-seat-icon-in{{
    from{{ {样式({'不透明度':0,'变换':'scale(0.5)'})} }}
    to{{ {样式({'不透明度':1,'变换':'scale(1)'})} }}
}}

{前缀}.introText{{ {样式({
    '显示':'inline-block','空白':'pre',
})} }}

{前缀}.introChar{{ {样式({
    '显示':'inline-block','空白':'pre','不透明度':0,
    '动画':f'{样式模块}-seat-char-in 0.4s ease-out forwards',
})} }}

@keyframes {样式模块}-seat-char-in{{
    from{{ {样式({'不透明度':0,'变换':f'translateY(4{像素})'})} }}
    to{{ {样式({'不透明度':1,'变换':'none'})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.introIcon,{前缀}.introChar{{ {样式({
        '动画':'none','不透明度':1,
    })} }}
}}

{前缀}.chevron{{ {样式({
    '弹性':'none','颜色':变量('dsw-alias-label-caption'),
})} }}

/* 菜单浮在选择钮下方：位置与层叠都写在这里 */
{前缀}.menu{{ {样式({
    '定位':'absolute','上':'calc(100% + 6px)','左':0,'层叠顺序':60,
    '显示':'flex','弹性方向':'column','间距':f'2{像素}',
    '最小宽度':f'280{像素}','内边距':f'4{像素}',
    '边框圆角':f'12{像素}','背景':变量('dsw-alias-bg-layer-2'),
    '盒阴影':变量('dsw-shadow-lv3'),
})} }}

{前缀}.item{{ {样式({
    '显示':'flex','弹性方向':'column','交叉轴对齐':'flex-start','间距':f'2{像素}',
    '最大宽度':f'280{像素}','内边距':f'8{像素} 10{像素}',
    '边框':0,'边框圆角':f'8{像素}','背景':'transparent',
    '颜色':'inherit','文本对齐':'left','光标':'pointer','字体':'inherit',
})} }}

{前缀}.item[aria-current='true']{{ {样式({
    '背景':变量('dsw-alias-bg-module-platform'),
})} }}

{前缀}.itemName{{ {样式({
    '字号':f'13{像素}','行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.itemDesc{{ {样式({
    '字号':f'12{像素}','行高':f'16{像素}',
    '颜色':变量('dsw-alias-label-caption'),'空白':'normal',
})} }}

{前缀}.refusal{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'6{像素}',
    '左外边距':f'8{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),'字号':f'12{像素}',
})} }}

{前缀}.refusalClose{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'18{像素}','高度':f'18{像素}','内边距':0,'边框':0,
    '边框圆角':变量('dsw-radius-xs'),'背景':'transparent',
    '颜色':'inherit','光标':'pointer',
})} }}

{前缀}.refusalClose:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.refusalClose:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'1{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'预设选择钮样式',
}]
