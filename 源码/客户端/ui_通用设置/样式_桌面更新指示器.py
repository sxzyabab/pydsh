'桌面更新指示器的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='desktopUpdate'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.indicator{{ {样式({
    '显示':'inline-grid','网格列模板':f'14{像素} max-content',
    '交叉轴对齐':'center','列间距':f'4{像素}','弹性':'none',
    '高度':f'28{像素}','内边距':f'0 8{像素}','盒模型':'border-box',
    '边框':'1px solid color-mix(in srgb, var(--dsw-alias-brand-primary-new-colorprimary-new-color) 20%, transparent)',
    '边框圆角':变量('dsw-radius-sm'),
    '颜色':变量('dsw-alias-brand-primary-new-colorprimary-new-color'),
    '背景':'color-mix(in srgb, var(--dsw-alias-brand-primary-new-colorprimary-new-color) 8%, transparent)',
    '字体族':'inherit','字号':f'12{像素}','字重':500,'行高':f'18{像素}',
    '文本对齐':'left','空白':'nowrap','光标':'pointer',
})} }}

{前缀}.icon{{ {样式({
    '显示':'grid','项目简写对齐':'center',
    '宽度':f'14{像素}','高度':f'14{像素}',
})} }}

{前缀}.badge{{ {样式({
    '定位':'absolute','行结束内嵌':f'2{像素}','上':f'2{像素}',
    '宽度':f'6{像素}','高度':f'6{像素}','边框圆角':'50%',
    '角形状':'round',
    '背景':变量('dsw-alias-brand-primary-new-colorprimary-new-color'),
})} }}

{前缀}.errorDot{{ {样式({
    '背景':'currentColor','宽度':f'6{像素}','高度':f'6{像素}',
    '边框圆角':'50%','角形状':'round',
})} }}

{前缀}.spinner{{ {样式({
    '动画':f'{样式模块}-spin 1s linear infinite',
})} }}

@keyframes {样式模块}-spin{{
    to{{ {样式({'变换':'rotate(360deg)'})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.spinner{{ {样式({'动画':'none'})} }}
}}

{前缀}.indicator[aria-disabled="true"]{{ {样式({'光标':'default'})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'桌面更新指示器样式',
}]
