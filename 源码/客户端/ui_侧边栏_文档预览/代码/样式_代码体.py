'代码体的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='code-body'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.renderer{{ {样式({
    '显示':'flex','弹性':'1 1 auto','弹性方向':'column',
    '宽度':'100%','高度':'100%','最小宽度':0,'最小高度':0,
    '溢出':'hidden','空白':'normal',
})} }}

{前缀}.renderer .code{{ {样式({
    变量('dsl-code-block-border-radius'):f'0{像素}',
    变量('dsl-code-block-line-white-space'):'pre',
    变量('dsl-code-block-background'):'transparent',
    '显示':'flex','弹性':'1 1 auto','弹性方向':'column',
    '高度':'100%','最小高度':0,'定位':'static','外边距':0,'最小宽度':0,
})} }}

{前缀}.renderer .code > [data-code-block-content]{{ {样式({
    '定位':'relative','显示':'block','弹性':'1 1 auto',
    '最小宽度':0,'最小高度':0,'溢出':'auto',
})} }}

{前缀}.renderer .code > [data-code-block-content]::-webkit-scrollbar-track{{ {样式({
    '外边距':f'2{像素}',
})} }}

{前缀}.renderer .code pre{{ {样式({
    '盒模型':'border-box','内边距':f'16{像素}','最小宽度':'100%',
    '溢出':'visible','空白':'pre','断词':'normal','溢出换行':'normal',
})} }}

{前缀}.renderer[data-wrap='true'] .code{{ {样式({
    变量('dsl-code-block-line-white-space'):'pre-wrap',
})} }}

{前缀}.renderer[data-wrap='true'] .code pre{{ {样式({
    '空白':'pre-wrap','溢出换行':'anywhere',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'代码体样式',
}]
