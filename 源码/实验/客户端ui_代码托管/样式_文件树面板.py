'文件树面板的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='forge-file-tree'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.pane{{ {样式({
    '显示':'none','定位':'relative','弹性':'none',
    '最小宽度':0,'最小高度':0,'盒模型':'border-box',
    '行起始边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
})} }}

{前缀}.pane[hidden]{{ {样式({'显示':'none'})} }}

{前缀}.pane[data-position='left']{{ {样式({
    '顺序':-1,'行起始边框':0,
    '行结束边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
})} }}

{前缀}.navigation{{ {样式({
    '高度':'100%','最小宽度':0,'垂直溢出':'auto',
})} }}

{前缀}.resize{{ {样式({
    '定位':'absolute','块向内嵌':0,'行起始内嵌':f'-4{像素}',
    '宽度':f'8{像素}','层叠顺序':2,'光标':'col-resize',
    '触摸动作':'none','用户选择':'none',
})} }}

{前缀}.resize::after{{ {样式({
    '内容':"''",'定位':'absolute','块向内嵌':0,
    '行起始内嵌':f'3{像素}','宽度':f'2{像素}',
})} }}

{前缀}.pane[data-position='left'] .resize{{ {样式({
    '行起始内嵌':'auto','行结束内嵌':f'-4{像素}',
})} }}

{前缀}.resize:focus-visible::after{{ {样式({
    '背景':变量('dsw-alias-state-business-primary'),
})} }}

@media (hover: hover){{
    {前缀}.resize:hover::after{{ {样式({
        '背景':变量('dsw-alias-state-business-primary'),
    })} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'文件树面板样式',
}]
