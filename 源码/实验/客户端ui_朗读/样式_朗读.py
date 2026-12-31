'朗读的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,像素,毫秒,秒

__all__=['样式模块','所有样式']

样式模块='ReadAloud'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.action{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','项目主轴对齐':'center',
    '弹性':'none','宽度':f'28{像素}','高度':f'28{像素}','内边距':f'6{像素}',
    '边框':0,'边框圆角':'var(--dsw-radius-sm)','背景':'transparent',
    '颜色':'var(--dsw-alias-label-tertiary)','光标':'pointer',
})} }}

{前缀}.action svg{{ {样式({'弹性':'none','宽度':f'16{像素}','高度':f'16{像素}'})} }}

{前缀}.action:hover:not(:disabled){{ {样式({
    '背景':'var(--dsw-alias-interactive-bg-hover)',
    '颜色':'var(--dsw-alias-label-secondary)',
})} }}

{前缀}.action:disabled{{ {样式({'不透明度':0.4,'光标':'default'})} }}

/*朗读进行中始终用业务色，在转录里任何位置都能认出正在读的那条*/
{前缀}.action[data-read-aloud='playing']{{ {样式({'颜色':'var(--dsw-alias-state-business-primary)'})} }}

{前缀}.loading,{前缀}.playing{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','项目主轴对齐':'center',
    '宽度':f'16{像素}','高度':f'16{像素}',
})} }}

{前缀}.loading{{ {样式({'间距':f'2{像素}'})} }}

{前缀}.loading i{{ {样式({
    '宽度':f'2{像素}','高度':f'5{像素}','边框圆角':f'1{像素}',
    '背景':'currentColor','不透明度':0.3,
    '动画':f'read-aloud-loading 1000{毫秒} ease-in-out infinite',
})} }}

{前缀}.loading i:nth-child(2){{ {样式({'动画延迟':f'0.15{秒}'})} }}
{前缀}.loading i:nth-child(3){{ {样式({'动画延迟':f'0.3{秒}'})} }}
{前缀}.loading i:nth-child(4){{ {样式({'动画延迟':f'0.45{秒}'})} }}

{前缀}.playing{{ {样式({'间距':f'1.5{像素}'})} }}

{前缀}.playing i{{ {样式({
    '宽度':f'1.5{像素}','边框圆角':f'1{像素}','背景':'currentColor',
    '动画':f'read-aloud-wave 900{毫秒} ease-in-out infinite',
})} }}

{前缀}.playing i:nth-child(1),{前缀}.playing i:nth-child(5){{ {样式({'高度':f'5{像素}'})} }}
{前缀}.playing i:nth-child(2),{前缀}.playing i:nth-child(4){{ {样式({'高度':f'9{像素}'})} }}
{前缀}.playing i:nth-child(3){{ {样式({'高度':f'14{像素}'})} }}

{前缀}.playing i:nth-child(2){{ {样式({'动画延迟':f'-0.72{秒}'})} }}
{前缀}.playing i:nth-child(3){{ {样式({'动画延迟':f'-0.54{秒}'})} }}
{前缀}.playing i:nth-child(4){{ {样式({'动画延迟':f'-0.36{秒}'})} }}
{前缀}.playing i:nth-child(5){{ {样式({'动画延迟':f'-0.18{秒}'})} }}

@keyframes read-aloud-loading{{
    0%,60%,100%{{ {样式({'不透明度':0.3})} }}
    30%{{ {样式({'不透明度':1})} }}
}}

@keyframes read-aloud-wave{{
    0%,100%{{ {样式({'变换':'scaleY(1)'})} }}
    50%{{ {样式({'变换':'scaleY(0.4)'})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.loading i,{前缀}.playing i{{ {样式({'动画':'none'})} }}
    {前缀}.loading i{{ {样式({'不透明度':0.6})} }}
}}

{前缀}.settings{{ {样式({'显示':'grid','间距':f'12{像素}','字号':f'13{像素}'})} }}

{前缀}.settings p{{ {样式({'外边距':0})} }}

{前缀}.status{{ {样式({
    '显示':'flex','弹性换行':'wrap','交叉轴对齐':'center','间距':f'8{像素} 12{像素}',
    '颜色':'var(--dsw-alias-label-secondary)',
})} }}

/*音色一行照语音输入偏好的排法：100 像素标签列，再是字段*/
{前缀}.voice{{ {样式({
    '显示':'grid','网格列模板':f'100{像素} minmax(120{像素}, 280{像素}) auto',
    '交叉轴对齐':'center','主轴对齐':'start','间距':f'12{像素}',
})} }}

{前缀}.voice select{{ {样式({
    '最小宽度':0,'边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '边框圆角':f'6{像素}','内边距':f'6{像素} 10{像素}',
    '背景':'transparent','颜色':'inherit','字体':'inherit',
})} }}

{前缀}.voice select:disabled{{ {样式({'不透明度':0.5,'光标':'default'})} }}

{前缀}.voiceError{{ {样式({
    '网格列':'2 / -1','颜色':'var(--dsw-alias-state-error-primary)',
    '字号':f'12{像素}','溢出换行':'anywhere',
})} }}

{前缀}.billing{{ {样式({
    '显示':'grid','间距':f'4{像素}','字号':f'12{像素}',
    '颜色':'var(--dsw-alias-label-tertiary)',
})} }}

{前缀}.link{{ {样式({
    '自身主轴对齐':'start','颜色':'var(--dsw-alias-link)','文本装饰':'none',
})} }}

@media (hover: hover){{
    {前缀}.link:hover{{ {样式({'文本装饰':'underline'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'朗读样式',
}]
