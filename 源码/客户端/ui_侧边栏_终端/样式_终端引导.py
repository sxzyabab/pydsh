'组件的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='终端引导'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.entry{{ {样式({
    '定位':'relative','盒模型':'border-box','显示':'flex',
    '交叉轴对齐':'center','间距':f'14{像素}','宽度':'100%',
    '最小高度':f'56{像素}','内边距':f'14{像素} 20{像素}','溢出':'hidden',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':变量('dsl-guide-entry-radius'),
    '背景':变量('dsw-alias-bg-layer-1'),
})} }}

{前缀}.main{{ {样式({
    '定位':'absolute','内嵌':0,'宽度':'100%','高度':'100%','边框圆角':0,
})} }}

{前缀}.main:focus-visible{{ {样式({'轮廓偏移':f'-2{像素}'})} }}

{前缀}.icon{{ {样式({
    '定位':'relative','显示':'flex','交叉轴对齐':'center','主轴对齐':'center',
    '弹性':'none','宽度':f'26{像素}','高度':f'26{像素}',
    '颜色':变量('dsw-alias-label-secondary'),'指针事件':'none',
})} }}

{前缀}.text{{ {样式({
    '定位':'relative','弹性':1,'显示':'flex','弹性方向':'column',
    '间距':f'3{像素}','最小宽度':0,'指针事件':'none',
})} }}

{前缀}.titleRow{{ {样式({
    '显示':'flex','交叉轴对齐':'center','最小宽度':0,'间距':f'4{像素}',
})} }}

{前缀}.title{{ {样式({
    '溢出':'hidden','颜色':变量('dsw-alias-label-primary'),
    '字号':f'14{像素}','行高':1.4,'空白':'nowrap','文本溢出':'ellipsis',
})} }}

{前缀}.description{{ {样式({
    '溢出':'hidden','颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'11{像素}','行高':1.4,'空白':'nowrap','文本溢出':'ellipsis',
})} }}

{前缀}.trigger{{ {样式({
    '弹性':'none','高度':f'20{像素}','宽度':f'20{像素}',
    '内边距':0,'边框圆角':f'4{像素}',
})} }}

{前缀}.trigger svg{{ {样式({
    '宽度':f'14{像素}','高度':f'14{像素}','颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.menu{{ {样式({'显示':'flex','弹性':'none','指针事件':'auto'})} }}

{前缀}.shortcut{{ {样式({'定位':'relative','指针事件':'none'})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'终端引导样式',
}]
