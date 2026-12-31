'文件卡的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='attachment-file-card'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.card{{ {样式({
    '定位':'relative','显示':'inline-flex','交叉轴对齐':'center',
    '间距':f'10{像素}','宽度':f'240{像素}','高度':f'64{像素}',
    '内边距':f'0 12{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2, rgba(0, 0, 0, 0.12))',
    '边框圆角':变量('dsw-radius-lg'),
    '背景':'var(--dsw-specific-input-major, transparent)',
    '盒模型':'border-box','文本对齐':'left',
})} }}

{前缀}.failed{{ {样式({
    '边框颜色':'var(--dsw-alias-state-error-primary, #d54941)',
})} }}

{前缀}.icon{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'28{像素}','高度':f'28{像素}',
})} }}

{前缀}.spinner{{ {样式({
    '宽度':f'20{像素}','高度':f'20{像素}',
    '边框':f'2{像素} solid currentColor',
    '上边框颜色':'transparent',
    '边框圆角':'50%','角形状':'round',
    '动画':'attachment-file-card-file-card-spin 0.8s linear infinite',
})} }}

@keyframes attachment-file-card-file-card-spin{{
    to{{ {样式({'变换':'rotate(360deg)'})} }}
}}

{前缀}.body{{ {样式({
    '显示':'flex','弹性':1,'弹性方向':'column','最小宽度':0,
    '内边距':f'8{像素} 0',
})} }}

{前缀}.retry{{ {样式({
    '内边距':0,'边框':0,'背景':'transparent','颜色':'inherit',
    '字体':'inherit','文本对齐':'left','光标':'pointer',
})} }}

{前缀}.name{{ {样式({
    '溢出':'hidden','空白':'nowrap','文本溢出':'ellipsis',
    '颜色':变量('dsw-alias-label-primary'),
    '字号':f'14{像素}','字重':500,'行高':f'22{像素}',
})} }}

{前缀}.meta{{ {样式({
    '溢出':'hidden','空白':'nowrap','文本溢出':'ellipsis',
    '颜色':'var(--dsw-alias-label-tertiary, rgba(0, 0, 0, 0.45))',
    '字号':f'12{像素}','行高':f'15{像素}',
})} }}

{前缀}.metaFailed{{ {样式({
    '颜色':'var(--dsw-alias-state-error-primary, #d54941)',
})} }}

{前缀}.remove{{ {样式({
    '定位':'absolute','上':f'6{像素}','右':f'6{像素}',
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'18{像素}','高度':f'18{像素}','内边距':0,
    '边框':'none','边框圆角':'50%','角形状':'round',
    '背景':'var(--dsw-alias-button-contrast-fill, rgba(0, 0, 0, 0.72))',
    '颜色':'var(--dsw-alias-label-primary-inverted, #fff)',
    '不透明度':0,'光标':'pointer',
    '过渡':'opacity 0.2s ease-in-out',
})} }}

{前缀}.card:hover {前缀}.remove,{前缀}.remove:focus-visible{{ {样式({
    '不透明度':1,
})} }}

@media (pointer: coarse){{
    {前缀}.remove{{ {样式({'不透明度':1})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.remove{{ {样式({'过渡':'none'})} }}
}}

{前缀}.card:hover {前缀}.name,{前缀}.card:focus-within {前缀}.name{{ {样式({
    '右内边距':f'18{像素}',
})} }}

{前缀}.removeFailed{{ {样式({
    '背景':'var(--dsw-alias-state-error-primary, #d54941)',
    '颜色':'#fff','不透明度':1,
})} }}

{前缀}.progressTrack{{ {样式({
    '定位':'absolute','右':f'12{像素}','下':f'5{像素}','左':f'12{像素}',
    '溢出':'hidden','高度':f'2{像素}','边框圆角':f'1{像素}',
    '背景':'var(--dsw-alias-fill-tertiary, rgba(0, 0, 0, 0.08))',
})} }}

{前缀}.progressBar{{ {样式({
    '显示':'block','宽度':'35%','高度':'100%',
    '边框圆角':'inherit',
    '背景':'var(--dsw-alias-brand-primary, #4d6bfe)',
    '动画':'attachment-file-card-file-card-progress 1.2s ease-in-out infinite alternate',
})} }}

{前缀}.progressBar[style]{{ {样式({'动画':'none'})} }}

@keyframes attachment-file-card-file-card-progress{{
    from{{ {样式({'变换':'translateX(-70%)'})} }}
    to{{ {样式({'变换':'translateX(220%)'})} }}
}}

@media (pointer: coarse){{
    {前缀}.remove{{ {样式({'不透明度':1})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'dsh-attachment-file-card',
}]
