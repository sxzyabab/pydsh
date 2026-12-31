'消息图的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='attachment-message-image'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.gallery{{ {样式({
    '显示':'flex','弹性换行':'wrap','间距':f'10{像素}','最大宽度':'100%',
})} }}

{前缀}.gallery[data-align='end']{{ {样式({
    '主轴对齐':'flex-end','自身交叉轴对齐':'flex-end',
})} }}

{前缀}.gallery[data-align='start']{{ {样式({
    '主轴对齐':'flex-start','自身交叉轴对齐':'flex-start',
})} }}

{前缀}.frame{{ {样式({
    '显示':'grid','弹性':'0 0 auto','项目简写对齐':'center',
    '最小宽度':f'44{像素}','最小高度':f'44{像素}','内边距':0,'溢出':'hidden',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2-darkmode-thin)',
    '边框圆角':变量('dsw-radius-xl'),
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '光标':'zoom-in',
})} }}

{前缀}.frame[data-variant='tile']{{ {样式({
    '宽度':f'64{像素}','高度':f'64{像素}',
    '最小宽度':f'64{像素}','最小高度':f'64{像素}',
})} }}

{前缀}.frame img{{ {样式({
    '显示':'block','宽度':'100%','高度':'100%','对象适应':'cover',
})} }}

{前缀}.loading,{前缀}.error{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}','行高':f'18{像素}',
})} }}

{前缀}.error{{ {样式({
    '最大宽度':f'240{像素}','内边距':f'10{像素} 12{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2-darkmode-thin)',
    '边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-interactive-bg-hover-danger'),
    '光标':'pointer',
})} }}

{前缀}.error[data-variant='tile']{{ {样式({
    '宽度':f'64{像素}','高度':f'64{像素}','内边距':f'4{像素}',
    '溢出':'hidden','边框圆角':变量('dsw-radius-xl'),
})} }}

{前缀}.frame[data-variant='thumbnail'],{前缀}.error[data-variant='thumbnail']{{ {样式({
    '盒模型':'border-box','显示':'grid','项目简写对齐':'center',
    '宽度':f'48{像素}','高度':f'48{像素}',
    '最小宽度':f'48{像素}','最小高度':f'48{像素}',
    '内边距':f'2{像素}','溢出':'hidden',
    '边框圆角':变量('dsw-radius-lg'),
})} }}

{前缀}.frame[data-variant='thumbnail'] img{{ {样式({
    '对象适应':'contain',
})} }}

{前缀}.spinner{{ {样式({
    '动画':'attachment-message-image-spinner-rotate 0.9s linear infinite',
})} }}

@keyframes attachment-message-image-spinner-rotate{{
    to{{ {样式({'变换':'rotate(360deg)'})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.spinner{{ {样式({'动画':'none'})} }}
}}

{前缀}.frame:focus-visible,{前缀}.error:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'2{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'dsh-attachment-message-image',
}]
