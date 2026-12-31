'预设标签的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='agent-preset-label'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.label{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'4{像素}',
    '最大宽度':f'180{像素}','内边距':f'0 2{像素} 0 0','高度':f'22{像素}',
    '边框圆角':变量('dsw-radius-xs'),
    '背景':变量('dsw-alias-fill-tsp-secondary'),
    '字号':f'12{像素}','行高':f'22{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '空白':'nowrap','溢出':'hidden','文本溢出':'ellipsis',
})} }}

{前缀}.icon{{ {样式({
    '弹性':'none','不透明度':0.7,
})} }}

@container (max-width: 540px){{
    {前缀}.label{{ {样式({'显示':'none'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'预设标签样式',
}]
