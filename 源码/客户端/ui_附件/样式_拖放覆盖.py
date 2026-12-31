'拖放覆盖的样式。选择器写成成品，自带 data-dsh-css 前缀，不再经过编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','样式文本','所有样式']

样式模块='attachment-drop-overlay'

#与组件写在节点上的 data-dsh-css 同值，选择器靠它划开各模块的 .mask
前缀='[data-dsh-css="attachment-drop-overlay"]'

#字面花括号写两组转义，并与替换字段之间留一个空格，避免 {{{ 连排
#空格会进输出，CSS 不认声明块内的空白，所以不影响解析
#动画名带模块前缀：@keyframes 是全局作用域，同名会互相覆盖
样式文本=f'''
{前缀}.mask{{ {样式({
    '定位':'fixed','内嵌':0,'层叠顺序':1000,
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'center',
    '指针事件':'none',
    '背景颜色':变量('dsw-alias-bg-mask-drop'),
    '背景滤镜':f'blur({10*像素})',
    '动画':f'attachment-drop-fade-in {160*毫秒} ease-out',
})} }}

@keyframes attachment-drop-fade-in{{
    from{{ {样式({'不透明度':0})} }}
    to{{ {样式({'不透明度':1})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.mask{{ {样式({'动画':'none'})} }}
}}

{前缀}.wrap{{ {样式({
    '显示':'flex','弹性方向':'column',
    '交叉轴对齐':'center',
    '上外边距':'-3%','内边距':f'0 {40*像素}',
    '颜色':变量('dsw-alias-label-primary'),
    '文本对齐':'center',
})} }}

{前缀}.illustration{{ {样式({
    '宽度':115*像素,'高度':84*像素,
    变量('dsh-drop-cyan'):'#9CE5ED',
    变量('dsh-drop-blue'):'#679EFE',
    变量('dsh-drop-front'):'#3964FE',
    变量('dsh-drop-paper'):'#fff',
    变量('dsh-drop-grey'):'#979DA6',
    变量('dsh-drop-badge'):'#F59E0B',
})} }}

{前缀}.title{{ {样式({
    '上外边距':16*像素,
    '字体':变量('dsw-font-l-20'),
})} }}

{前缀}.desc{{ {样式({
    '上外边距':16*像素,
    '字体':变量('dsw-font-s-14'),
    '颜色':变量('dsw-alias-label-tertiary'),
    '空白':'pre-wrap',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',#css字符串/css文件
    '内容':样式文本,#Path或str
    'ID':'dsh-attachment-drop-overlay'
}]