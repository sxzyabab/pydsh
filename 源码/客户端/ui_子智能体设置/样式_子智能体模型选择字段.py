'子智能体模型选择字段的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='subagentModels'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.permission{{ {样式({
    '显示':'grid','间距':f'6{像素}','内边距':f'12{像素} 0',
})} }}

{前缀}.toggleRow{{ {样式({
    '显示':'flex','交叉轴对齐':'flex-start','主轴对齐':'space-between',
    '间距':f'16{像素}','字号':f'13{像素}','行高':1.5,
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.toggleLabel{{ {样式({
    '弹性':'1','最小宽度':'0',
})} }}

{前缀}.selection{{ {样式({
    '显示':'grid','间距':f'10{像素}',
})} }}

{前缀}.hint,{前缀}.notice,{前缀}.invalid,{前缀}.conflict{{ {样式({
    '外边距':0,'字号':f'12{像素}','行高':1.5,
})} }}

{前缀}.hint,{前缀}.notice{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.invalid,{前缀}.conflict{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.catalogError{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'12{像素}','字号':f'12{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.catalogError button{{ {样式({
    '边框':0,'内边距':0,'背景':'transparent',
    '颜色':变量('dsw-alias-brand-primary'),'光标':'pointer',
})} }}

{前缀}.models{{ {样式({
    '显示':'grid','间距':f'6{像素}','最小宽度':'0',
    '最大高度':f'280{像素}','外边距':0,'内边距':f'10{像素}',
    '溢出':'auto',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-lg'),
})} }}

{前缀}.models legend{{ {样式({
    '内边距':f'0 4{像素}','字号':f'12{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.modelGroup{{ {样式({
    '显示':'grid','间距':f'6{像素}',
})} }}

{前缀}.modelGroup + {前缀}.modelGroup{{ {样式({
    '上外边距':f'4{像素}','上内边距':f'10{像素}',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
})} }}

{前缀}.providerName{{ {样式({
    '内边距':f'0 6{像素}','字号':f'11{像素}','字重':500,
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.model{{ {样式({
    '显示':'grid',
    '网格列模板':'auto minmax(0, 1fr) auto',
    '交叉轴对齐':'center','间距':f'8{像素}','最小宽度':'0',
    '内边距':f'6{像素}',
    '边框圆角':变量('dsw-radius-md'),
    '光标':'pointer',
})} }}

{前缀}.model:hover{{ {样式({
    '背景':变量('dsw-alias-bg-layer-4'),
})} }}

{前缀}.modelName,{前缀}.route{{ {样式({
    '显示':'block','溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.modelName{{ {样式({
    '字号':f'13{像素}','颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.route{{ {样式({
    '上外边距':f'2{像素}','字号':f'11{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.unavailable{{ {样式({
    '字号':f'11{像素}','颜色':变量('dsw-alias-label-tertiary'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'子智能体模型节样式',
}]
