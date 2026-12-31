'预设帮助的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='agent-preset-overlay'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
/* 双类：与浮层几何的 .dialog 同作用域，特异性压过基础几何 */
{前缀}.dialog.helpDialog{{ {样式({
    '盒模型':'border-box',
    '宽度':'min(640px, 100%)','高度':'min(600px, 100%)',
    '最大高度':'100%','内边距':0,'间距':0,
})} }}

{前缀}.helpLayout{{ {样式({
    '显示':'flex','弹性方向':'column','最小高度':'0','高度':'100%',
})} }}

{前缀}.helpHeader{{ {样式({
    '弹性':'none','内边距':f'24{像素} 24{像素} 20{像素} 28{像素}',
})} }}

{前缀}.helpIntro{{ {样式({
    '外边距':f'8{像素} 0 0','字号':f'14{像素}','行高':f'22{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.helpTabs{{ {样式({
    '弹性':'none','显示':'flex','间距':f'4{像素}',
    '外边距':f'0 28{像素} 18{像素}',
})} }}

/* 页签的选中态靠 aria-selected，不看内联样式 */
{前缀}.tab{{ {样式({
    '内边距':f'6{像素} 14{像素}','边框':0,'边框圆角':'999px','角形状':'round',
    '背景':'transparent','颜色':'inherit','光标':'pointer',
    '字体':'inherit','字号':f'13{像素}',
})} }}

{前缀}.tab[aria-selected='true']{{ {样式({
    '背景':变量('dsw-alias-bg-module-platform'),
})} }}

{前缀}.helpPanel{{ {样式({
    变量('dsh-scrollbar-thumb'):变量('dsw-alias-scrollbar-bg-l2'),
    变量('dsh-scrollbar-thumb-hover'):变量('dsw-alias-scrollbar-hover-l2'),
    '弹性':1,'最小高度':'0','垂直溢出':'auto',
    '过度滚动行为':'contain','滚动条槽':'stable',
    '内边距':f'0 24{像素} 24{像素} 28{像素}',
    '字号':f'16{像素}','颜色':变量('dsw-alias-label-primary'),
    '溢出换行':'anywhere',
})} }}

{前缀}.helpPanel:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'-2{像素}',
})} }}

{前缀}.helpPanel h3{{ {样式({
    '外边距':f'28{像素} 0 10{像素}','字号':f'16{像素}','行高':f'24{像素}','字重':600,
})} }}

{前缀}.helpPanel h3:first-child{{ {样式({'上外边距':0})} }}

{前缀}.helpPanel p{{ {样式({
    '外边距':f'0 0 16{像素}','字号':f'16{像素}','行高':1.625,
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.helpPanel blockquote{{ {样式({
    '外边距':f'10{像素} 0 14{像素}','内边距':f'14{像素} 16{像素}',
    '边框':0,'边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-alias-bg-module-platform'),
})} }}

{前缀}.helpPanel blockquote p{{ {样式({
    '外边距':0,'颜色':变量('dsw-alias-label-primary'),
})} }}

/* Usage pages emphasize the example input. */
{前缀}.helpPanel[data-help-page='usage'] p{{ {样式({
    '下外边距':f'12{像素}','字号':f'14{像素}','行高':f'22{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.helpPanel[data-help-page='usage'] h3{{ {样式({'外边距':0})} }}

{前缀}.helpExample + {前缀}.helpExample{{ {样式({
    '上外边距':f'28{像素}',
})} }}

{前缀}.helpExampleHeader{{ {样式({
    '显示':'flex','弹性换行':'wrap','交叉轴对齐':'center',
    '间距':f'8{像素} 10{像素}','下外边距':f'8{像素}',
})} }}

{前缀}.helpExampleTag{{ {样式({
    '弹性收缩':0,'间距':f'4{像素}','显示':'inline-flex','交叉轴对齐':'center',
    '边框圆角':'999px','角形状':'round','内边距':f'1{像素} 8{像素}',
    '字号':f'11{像素}','行高':f'17{像素}','字重':500,'空白':'nowrap',
    '背景':变量('dsw-alias-bg-module-platform'),
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.helpPanel[data-help-page='usage'] blockquote{{ {样式({
    '外边距':f'8{像素} 0','内边距':f'12{像素} 16{像素}',
})} }}

{前缀}.helpPanel[data-help-page='usage'] blockquote p{{ {样式({
    '外边距':0,'字号':f'16{像素}','行高':f'26{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'预设帮助样式',
}]
