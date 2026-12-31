'字段的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='settings-field'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.field{{ {样式({
    '显示':'flex','弹性方向':'column',
    '间距':f'6{像素}','内边距':f'12{像素} 0',
})} }}

{前缀}.field + {前缀}.field{{ {样式({
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.head{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
})} }}

{前缀}.label{{ {样式({
    '弹性':1,'最小宽度':0,'字号':f'13{像素}','字重':500,
    '行高':1.5,'颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.labelGroup{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'4{像素}',
    '弹性':1,'最小宽度':0,
})} }}

{前缀}.labelGroup > {前缀}.label{{ {样式({'弹性':'0 1 auto'})} }}

{前缀}.helpButton{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '弹性':'none','宽度':f'24{像素}','高度':f'24{像素}',
    '内边距':0,'边框':0,'边框圆角':变量('dsw-radius-sm'),
    '背景':'none','颜色':变量('dsw-alias-label-tertiary'),
    '光标':'pointer',
})} }}

{前缀}.helpButton:hover,{前缀}.helpButton[aria-expanded='true']{{ {样式({
    '背景':变量('dsw-alias-bg-layer-4'),
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.help{{ {样式({
    '内边距':f'10{像素} 0 0','字号':f'12{像素}','行高':1.6,
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.badges{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'8{像素}',
})} }}

{前缀}.reset{{ {样式({
    '边框':'none','背景':'none','内边距':0,'字体':'inherit',
    '字号':f'12{像素}','行高':1.5,
    '颜色':变量('dsw-alias-label-secondary'),'光标':'pointer',
})} }}

{前缀}.reset:disabled{{ {样式({'光标':'default'})} }}

{前缀}.input{{ {样式({
    '高度':f'34{像素}','内边距':f'0 12{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-bg-layer-3'),
    '字体':'inherit','字号':f'13{像素}','行高':1.5,
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.input:focus-visible{{ {样式({
    '轮廓':'none','边框颜色':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.input:disabled{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),'光标':'default',
})} }}

{前缀}.input[aria-invalid='true']{{ {样式({
    '边框颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.invalid{{ {样式({
    '外边距':0,'字号':f'12{像素}','行高':1.5,
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.hint{{ {样式({
    '外边距':0,'字号':f'12{像素}','行高':1.5,
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

/* 有校验的字段总是画一行提示，空着时靠这个类不占位；就地显示非法时去掉它 */
{前缀}.hintEmpty{{ {样式({'显示':'none'})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'设置字段样式',
}]
