'分段控制的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='segmented'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.control{{ {样式({
    '定位':'relative','显示':'inline-grid',
    '网格自动流向':'column','网格自动列':'1fr',
    '间距':f'2{像素}','内边距':f'4{像素}',
    '边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.indicator{{ {样式({
    '定位':'absolute','上':f'4{像素}','左':f'4{像素}',
    '宽度':'calc((100% - 8px - 2px * (var(--dsh-segment-count) - 1)) / var(--dsh-segment-count))',
    '高度':'calc(100% - 8px)',
    '边框':0,'边框圆角':变量('dsw-radius-sm'),
    '背景':变量('dsw-alias-bg-layer-1'),
    '盒阴影':变量('dsw-elevation-soft'),
    '变换':'translateX(calc(var(--dsh-segment-index) * (100% + 2px)))',
    '过渡':f'transform 160{毫秒} ease','指针事件':'none',
})} }}

{前缀}.tab{{ {样式({
    '盒模型':'border-box','定位':'relative','层叠顺序':1,
    '高度':f'28{像素}','内边距':f'0 16{像素}',
    '边框':0,'边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent','颜色':变量('dsw-alias-label-secondary'),
    '字体':'inherit','字号':f'13{像素}','行高':f'20{像素}',
    '字重':500,'空白':'nowrap','光标':'pointer',
    '过渡':f'color 120{毫秒} ease',
})} }}

{前缀}.tab:hover:not(:disabled),{前缀}.tab[aria-selected='true']{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.tab:disabled{{ {样式({
    '光标':'default','不透明度':0.4,
})} }}

{前缀}.tab:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'-2{像素}',
})} }}

@media (prefers-reduced-motion: reduce){{
    {前缀}.indicator,{前缀}.tab{{ {样式({'过渡':'none'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'分段控制样式',
}]
