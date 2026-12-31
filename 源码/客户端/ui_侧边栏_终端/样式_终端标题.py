'组件的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='终端标题'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.title{{ {样式({
    '最小宽度':0,'溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.name{{ {样式({
    '宽度':f'120{像素}','最小宽度':f'48{像素}','最大宽度':'100%',
    '内边距':f'0 4{像素}','颜色':'inherit','字体':'inherit',
    '背景':变量('dsw-alias-bg-l1'),
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':变量('dsw-radius-sm'),'轮廓':'none',
})} }}

{前缀}.badge{{ {样式({'显示':'inline-flex','弹性':'none'})} }}

/* 标题标签与就地改名输入框 */
{前缀}.label{{ {样式({
    '最小宽度':0,'溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.editor{{ {样式({
    '宽度':f'120{像素}','最小宽度':f'48{像素}','最大宽度':'100%',
    '内边距':f'0 4{像素}','颜色':'inherit','字体':'inherit',
    '背景':变量('dsw-alias-bg-l1'),
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':变量('dsw-radius-sm'),'轮廓':'none',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'终端标题样式',
}]
