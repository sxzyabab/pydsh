'分段标签页的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='segmented-tabs'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.tabs{{ {样式({
    '定位':'relative','显示':'grid',
    '网格自动流向':'column','网格自动列':'1fr',
    '内边距':f'4{像素}',
    '边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-alias-bg-module-platform'),
})} }}

{前缀}.indicator{{ {样式({
    '定位':'absolute','内嵌':f'4{像素} auto 4{像素} 4{像素}',
    '宽度':'calc((100% - 8px) / var(--dsh-segment-count))',
    '变换':'translateX(calc(var(--dsh-segment-index) * 100%))',
    '盒模型':'border-box',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-bg-layer-3'),
    '过渡':f'transform 180{毫秒} ease','指针事件':'none',
})} }}

{前缀}.tab{{ {样式({
    '定位':'relative','项目主轴对齐':'center',
    '高度':f'34{像素}','内边距':f'0 12{像素}',
    '边框':0,'边框圆角':变量('dsw-radius-md'),
    '字体':'inherit','字号':f'14{像素}','行高':f'20{像素}',
    '背景':'transparent','颜色':变量('dsw-alias-label-secondary'),
    '光标':'pointer','过渡':f'color 180{毫秒} ease',
})} }}

{前缀}.tab:hover,{前缀}.tab[aria-selected='true']{{ {样式({
    '背景':'transparent','颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.tab[aria-selected='true']{{ {样式({'字重':600})} }}

{前缀}.tab:focus-visible{{ {样式({
    '轮廓':'none','文本装饰':'underline',
    '文本装饰粗细':f'1{像素}','下划线偏移':f'4{像素}',
})} }}

@media (prefers-reduced-motion: reduce){{
    {前缀}.indicator,{前缀}.tab{{ {样式({'过渡':'none'})} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'分段标签页样式',
}]
