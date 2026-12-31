'插件推荐卡片的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='plugin-card'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.header{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'12{像素}','内边距':f'10{像素} 20{像素}',
    '背景':变量('dsw-alias-bg-module-platform'),
    '字号':f'12{像素}','行高':1.5,'颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.badge{{ {样式({'字号':f'12{像素}'})} }}

{前缀}.body{{ {样式({'内边距':f'20{像素}'})} }}

{前缀}.details{{ {样式({
    '显示':'block','盒模型':'border-box','宽度':f'calc(100% + 16{像素})',
    '外边距':f'-8{像素}','内边距':f'8{像素}','边框':0,
    '边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent','颜色':'inherit','字体':'inherit',
    '文本对齐':'start','光标':'pointer',
    '过渡':f'background-color 120{毫秒} ease',
})} }}

@media (hover: hover){{
    {前缀}.details:hover{{ {样式({'背景':变量('dsw-alias-interactive-bg-hover')})} }}
}}

{前缀}.details:focus-visible{{ {样式({
    '轮廓':'none','背景':变量('dsw-alias-interactive-bg-hover'),
    '盒阴影':'inset 0 0 0 2px var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
})} }}

{前缀}.title{{ {样式({
    '显示':'block','字号':f'16{像素}','字重':'500','行高':1.5,
    '溢出换行':'anywhere',
})} }}

{前缀}.description{{ {样式({
    '显示':'block','外边距':f'8{像素} 0 0','字号':f'13{像素}','行高':1.7,
    '颜色':变量('dsw-alias-label-secondary'),'溢出换行':'anywhere',
})} }}

{前缀}.placeholder{{ {样式({
    '显示':'inline-block','宽度':'50%','高度':'0.8em','垂直对齐':'middle',
    '边框圆角':变量('dsw-radius-xs'),
    '背景':变量('dsw-alias-bg-skeleton'),
})} }}

{前缀}.footer{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'12{像素}','上外边距':f'16{像素}','上内边距':f'16{像素}',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '弹性换行':'wrap',
})} }}

{前缀}.scope{{ {样式({
    '字号':f'12{像素}','行高':1.5,'颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.actions{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}','左外边距':'auto',
})} }}

{前缀}.status{{ {样式({
    '外边距':f'16{像素} 0 0','上内边距':f'12{像素}',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '字号':f'12{像素}','行高':1.6,'颜色':变量('dsw-alias-label-secondary'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'插件推荐卡片样式',
}]
