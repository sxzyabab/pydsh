'计划审阅面板的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='PlanReviewPanel'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.frame{{ {样式({
    '显示':'flex','主轴对齐':'center',
    '内边距':'6px calc(var(--dsh-composer-side-clearance) + 16px) 10px',
})} }}

{前缀}.card{{ {样式({
    '显示':'flex','溢出':'hidden','弹性方向':'column',
    '宽度':'100%','最大宽度':变量('dsh-chat-content-width'),
    变量('dsw-elevation-stroke-color'):'var(--dsw-alias-border-l2)',
    '边框':0,'边框圆角':变量('dsw-radius-xl'),
    '背景':变量('dsw-specific-input-major'),
    '盒阴影':变量('dsw-elevation-panel'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.card,{前缀}.card *{{ {样式({'盒模型':'border-box'})} }}

{前缀}.strip{{ {样式({
    '显示':'flex','交叉轴对齐':'center','弹性收缩':0,'间距':f'8{像素}',
    '内边距':f'12{像素} 16{像素}',
    '背景':变量('dsw-alias-state-warn-tertiary'),
    '颜色':变量('dsw-alias-state-warn-primary'),
    '字号':f'14{像素}','行高':f'20{像素}',
})} }}

{前缀}.footer{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '弹性收缩':0,'间距':f'12{像素}',
    '内边距':f'8{像素} 16{像素} 12{像素}',
})} }}

{前缀}.feedback{{ {样式({
    '最小高度':f'16{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),
    '字号':f'11{像素}','行高':f'16{像素}',
})} }}

{前缀}.actions{{ {样式({
    '显示':'flex','交叉轴对齐':'center','弹性收缩':0,'间距':f'8{像素}',
})} }}

{前缀}.summary{{ {样式({
    '最小宽度':0,'内边距':f'14{像素} 16{像素} 12{像素}',
})} }}

{前缀}.title{{ {样式({
    '外边距':0,'溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
    '字号':f'15{像素}','字重':500,'行高':f'22{像素}',
})} }}

{前缀}.description{{ {样式({
    '显示':'-webkit-box',
    '-webkit-box-orient':'vertical',
    '-webkit-line-clamp':2,
    '溢出':'hidden','上外边距':f'8{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'14{像素}','行高':f'24{像素}',
})} }}

{前缀}.discuss{{ {样式({'间距':f'6{像素}'})} }}

@media (max-width: 720px){{
    {前缀}.card{{ {样式({'边框圆角':变量('dsw-radius-xl')})} }}
    {前缀}.footer{{ {样式({
        '交叉轴对齐':'flex-end','内边距':f'8{像素} 12{像素} 10{像素}',
    })} }}
}}

{前缀}.previewActions{{ {样式({
    '左外边距':'auto','显示':'flex','交叉轴对齐':'center',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'计划审阅面板样式',
}]
