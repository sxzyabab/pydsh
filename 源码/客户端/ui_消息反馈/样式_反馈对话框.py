'反馈对话框的样式。卡片规则用类名压过模态几何，其余自带 data-dsh-css 前缀'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='feedback-dialog'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
/* 卡片还带着模态的样式模块；用反馈框类名加一层提高优先级，不改它的属性 */
.dialog.dialog.反馈框{{ {样式({
    '间距':f'38{像素}',
    '宽度':f'min(488{像素}, 100%)',
    '边框圆角':变量('dsw-radius-panel'),
})} }}

{前缀}.categories{{ {样式({
    '显示':'flex','弹性换行':'wrap','间距':f'8{像素}',
    '上外边距':f'-14{像素}',
})} }}

{前缀}.chip{{ {样式({
    '高度':f'28{像素}','内边距':f'0 12{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent',
    '颜色':变量('dsw-alias-label-primary'),
    '字体':'inherit',
    '字号':f'13{像素}','行高':f'18{像素}',
    '光标':'pointer',
    '过渡':f'background-color {120*毫秒} ease, border-color {120*毫秒} ease, color {120*毫秒} ease',
})} }}

{前缀}.chip:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.chip:disabled{{ {样式({
    '光标':'default','不透明度':0.4,
})} }}

{前缀}.chip:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'2{像素}',
})} }}

{前缀}.chipActive,{前缀}.chipActive:hover:not(:disabled){{ {样式({
    '边框颜色':变量('dsw-alias-button-primary-fill'),
    '背景':变量('dsw-alias-button-primary-fill'),
    '颜色':变量('dsw-alias-label-primary-foreground'),
})} }}

{前缀}.detail{{ {样式({
    '显示':'block','宽度':'100%',
    '最小高度':f'116{像素}','最大高度':f'280{像素}',
    '盒模型':'border-box',
    '上外边距':f'18{像素}','内边距':f'12{像素} 14{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-alias-bg-layer-1'),
    '颜色':变量('dsw-alias-label-primary'),
    '字体':'inherit',
    '字号':f'14{像素}','行高':f'22{像素}',
    '字段尺寸':'content',
    '调整大小':'none',
    '过渡':f'border-color {120*毫秒} ease, box-shadow {120*毫秒} ease',
})} }}

{前缀}.detail::placeholder{{ {样式({
    '颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.detail:focus{{ {样式({
    '轮廓':'none',
    '边框颜色':变量('dsw-alias-border-l3'),
    '盒阴影':'0 0 0 1px var(--dsw-alias-state-business-primary)',
})} }}

{前缀}.submit{{ {样式({
    '宽度':'100%','高度':f'44{像素}',
    '边框':'none',
    '边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-alias-button-primary-fill'),
    '颜色':变量('dsw-alias-label-primary-foreground'),
    '字体':'inherit',
    '字号':f'14{像素}','字重':500,
    '光标':'pointer',
})} }}

{前缀}.submit:disabled{{ {样式({
    '光标':'not-allowed','不透明度':0.4,
})} }}

@media (prefers-reduced-motion: reduce){{
    {前缀}.chip,{前缀}.detail{{ {样式({'过渡':'none'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'反馈对话框样式',
}]
