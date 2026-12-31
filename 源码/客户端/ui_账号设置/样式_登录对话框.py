'登录对话框的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='登录对话框'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.dialog{{ {样式({
    '用户选择':'none','盒模型':'border-box',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-inverted)',
})} }}

{前缀}.content{{ {样式({
    '显示':'flex','弹性方向':'column','宽度':'100%',
})} }}

{前缀}.header{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '间距':f'8{像素}','内边距':f'22{像素} 24{像素} 12{像素}',
})} }}

{前缀}.title{{ {样式({
    '外边距':0,'字号':f'16{像素}','行高':f'24{像素}','字重':500,
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.close{{ {样式({
    '盒模型':'border-box','显示':'inline-flex','弹性':'none',
    '交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'28{像素}','高度':f'28{像素}','内边距':f'6{像素}',
    '边框':0,'边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent','颜色':变量('dsw-alias-label-primary'),
    '光标':'pointer',
})} }}

{前缀}.close:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.actions{{ {样式({
    '盒模型':'border-box','显示':'flex','主轴对齐':'flex-end',
    '交叉轴对齐':'center','宽度':'100%',
    '内边距':f'0 24{像素}','间距':f'8{像素}',
})} }}

/* 这两个按钮是本对话框专用的外观，不借共享按钮的模块，配色与禁用态在这里给全 */
{前缀}.primaryButton,{前缀}.secondaryButton{{ {样式({
    '盒模型':'border-box','最小宽度':f'72{像素}','高度':f'36{像素}',
    '边框圆角':变量('dsw-radius-md'),
    '字号':f'14{像素}','行高':f'22{像素}','光标':'pointer',
})} }}

{前缀}.primaryButton{{ {样式({
    '内边距':f'0 16{像素}','字重':500,'边框':0,
    '背景':变量('dsw-alias-button-primary-fill'),
    '颜色':变量('dsw-alias-label-primary-foreground'),
})} }}

{前缀}.primaryButton:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-button-primary-hover'),
})} }}

{前缀}.secondaryButton{{ {样式({
    '内边距':f'0 14{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '背景':'transparent','颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.secondaryButton:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.primaryButton:disabled,{前缀}.secondaryButton:disabled{{ {样式({
    '光标':'not-allowed','不透明度':0.4,
})} }}

{前缀}.description{{ {样式({
    '外边距':0,'内边距':f'0 24{像素}',
    '字号':f'14{像素}','行高':f'22{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.link{{ {样式({
    '边框':0,'内边距':0,'背景':'transparent','颜色':'inherit',
    '字体':'inherit','文本装饰':'underline','光标':'pointer',
})} }}

{前缀}.spinner{{ {样式({
    '弹性':'none','动画':f'{样式模块}-spin 1s linear infinite',
})} }}

{前缀}.primaryButton:has({前缀}.spinner){{ {样式({'不透明度':1})} }}

@keyframes {样式模块}-spin{{
    to{{ {样式({'变换':'rotate(360deg)'})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.spinner{{ {样式({'动画':'none'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'登录对话框样式',
}]
