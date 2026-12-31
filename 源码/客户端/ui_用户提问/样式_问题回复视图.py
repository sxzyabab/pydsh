'问题回复视图的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='QuestionReplyView'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.row{{ {样式({
    '显示':'flex','弹性方向':'column','主轴对齐':'flex-end',
    '交叉轴对齐':'flex-end','间距':f'6{像素}','内边距':f'4{像素} 0',
})} }}

{前缀}.bubble{{ {样式({
    '最大宽度':'72%','内边距':f'10{像素} 16{像素}',
    '边框圆角':变量('dsw-radius-xl'),
    '背景':变量('dsw-specific-bubble'),
    '颜色':变量('dsw-alias-label-primary'),
    '光标':'pointer',
    '字号':'var(--dsh-content-font-size, 14px)',
    '行高':'calc(22px + var(--dsh-content-font-delta, 0px))',
    '文本对齐':'left','溢出换行':'anywhere','空白':'pre-wrap',
})} }}

{前缀}.toggle{{ {样式({
    '宽度':'100%','内边距':0,'边框':0,'背景':'transparent',
    '颜色':'inherit','光标':'pointer','字体':'inherit','文本对齐':'left',
})} }}

{前缀}.toggle:focus-visible{{ {样式({
    '轮廓':'2px solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'2{像素}',
})} }}

{前缀}.bubble:has({前缀}.toggle:focus-visible){{ {样式({
    '盒阴影':'0 0 0 2px var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
})} }}

{前缀}.labelRow{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'3{像素}',
})} }}

{前缀}.caret{{ {样式({
    '显示':'inline-flex','颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.caret svg{{ {样式({'宽度':f'12{像素}','高度':f'12{像素}'})} }}

{前缀}.label{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),'显示':'block',
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '行高':'calc(18px + var(--dsh-content-font-delta-secondary, 0px))',
})} }}

{前缀}.summary{{ {样式({
    '显示':'block','上外边距':f'3{像素}',
    '颜色':变量('dsw-alias-label-primary'),
    '字号':'var(--dsh-content-font-size, 14px)',
})} }}

{前缀}.text{{ {样式({'外边距':f'8{像素} 0 0'})} }}

{前缀}.details{{ {样式({
    '外边距':f'8{像素} 0 0','上内边距':f'8{像素}',
    '上边框':'1px solid color-mix(in srgb, var(--dsw-alias-label-secondary) 24%, transparent)',
})} }}

{前缀}.details > div + div{{ {样式({'上外边距':f'12{像素}'})} }}

{前缀}.details dt{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),'字号':f'12{像素}',
})} }}

{前缀}.question{{ {样式({'显示':'grid','间距':f'3{像素}'})} }}

{前缀}.header,{前缀}.detail,{前缀}.options{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),'字号':f'11{像素}',
})} }}

{前缀}.questionText{{ {样式({'颜色':变量('dsw-alias-label-primary')})} }}

{前缀}.options{{ {样式({
    '外边距':0,'左内边距':f'16{像素}',
})} }}

{前缀}.details dd{{ {样式({'外边距':f'4{像素} 0 0'})} }}

{前缀}.answer{{ {样式({'字号':f'14{像素}'})} }}

{前缀}.answerLabel{{ {样式({
    '右外边距':f'4{像素}',
    '颜色':变量('dsw-alias-label-secondary'),'字号':f'12{像素}',
})} }}

{前缀}.actions{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '高度':f'28{像素}','右内边距':f'4{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.time{{ {样式({
    '右内边距':f'4{像素}','字号':f'13{像素}',
    '行高':f'24{像素}','空白':'nowrap',
})} }}

{前缀}.action{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'28{像素}','高度':f'28{像素}','内边距':f'6{像素}',
    '边框':'none','边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent','颜色':'inherit','光标':'pointer',
})} }}

{前缀}.action svg{{ {样式({'宽度':f'15{像素}','高度':f'15{像素}'})} }}

{前缀}.action:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-secondary'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'问题回复视图样式',
}]
