'询问问题卡片的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='dsh-tool-ask-card'
前缀=f'[data-dsh-css="{样式模块}"]'

行高算式='calc(24px + var(--dsh-content-font-delta, 0px))'
正文字号='var(--dsh-content-font-size, 14px)'

# 未答判定和已答问答对的类名规则，整段交给页面
样式文本=f'''
{前缀}.card{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'16{像素}',
    '最大高度':f'360{像素}','外边距':f'4{像素} 0 4{像素} 4{像素}',
    '内边距':f'16{像素} 20{像素}','垂直溢出':'auto',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-alias-bg-base'),
})} }}

{前缀}.item{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'2{像素}','最小宽度':0,
})} }}

{前缀}.question,{前缀}.answer{{ {样式({
    '外边距':0,'空白':'pre-wrap','溢出换行':'anywhere',
    '字号':正文字号,'行高':行高算式,
})} }}

{前缀}.question{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.answer{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.answerLine{{ {样式({
    '显示':'block',
})} }}

{前缀}.skipped{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.verdict{{ {样式({
    '外边距':0,'颜色':变量('dsw-alias-label-primary'),
    '字号':正文字号,'行高':行高算式,
})} }}

{前缀}.questionList{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'8{像素}',
    '外边距':0,'左内边距':f'20{像素}',
})} }}

{前缀}.unansweredQuestion{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
    '空白':'pre-wrap','溢出换行':'anywhere',
    '字号':正文字号,'行高':行高算式,
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'dsh-tool-ask-card',
}]
