'配置字段的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='config-field'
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
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'8{像素}',
})} }}

{前缀}.head label{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
    '字号':f'13{像素}','字重':500,
})} }}

{前缀}.head button{{ {样式({
    '边框':'none','背景':'none',
    '颜色':变量('dsw-alias-label-secondary'),
    '字体':'inherit','光标':'pointer',
})} }}

{前缀}.field input,{前缀}.field select,{前缀}.field textarea{{ {样式({
    '内边距':f'6{像素} 12{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-bg-layer-3'),
    '颜色':变量('dsw-alias-label-primary'),'字体':'inherit',
})} }}

{前缀}.field textarea{{ {样式({'调整大小':'vertical'})} }}

{前缀}.field [aria-invalid='true']{{ {样式({
    '边框颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.field p{{ {样式({
    '外边距':0,'颜色':变量('dsw-alias-state-error-primary'),
    '字号':f'12{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'配置字段样式',
}]
