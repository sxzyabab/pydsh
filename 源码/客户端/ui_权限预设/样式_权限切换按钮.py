'当前会话权限切换按钮的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='permission-select'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.trigger{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'4{像素}',
    '最小宽度':'0','最大宽度':f'220{像素}','高度':f'28{像素}',
    '内边距':f'0 4{像素} 0 8{像素}','边框':'none',
    '边框圆角':变量('dsw-radius-sm'),
    '轮廓':'none','背景':'transparent',
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'13{像素}','行高':f'20{像素}','字重':500,'光标':'pointer',
})} }}

{前缀}.trigger:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.trigger:focus-visible{{ {样式({
    '盒阴影':'0 0 0 2px var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
})} }}

{前缀}.trigger:disabled{{ {样式({
    '颜色':变量('dsw-alias-label-dimmed'),'光标':'default',
})} }}

{前缀}.triggerIcon{{ {样式({
    '显示':'inline-flex','弹性':'0 0 auto',
})} }}

{前缀}.triggerIcon svg{{ {样式({
    '宽度':f'14{像素}','高度':f'14{像素}',
})} }}

{前缀}.triggerLabel{{ {样式({
    '最小宽度':'0','溢出':'hidden','文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.chevron{{ {样式({
    '显示':'inline-flex','弹性':'0 0 auto',
    '颜色':变量('dsw-alias-label-caption'),
    '过渡':f'transform {120*毫秒} ease',
})} }}

@container (max-width: 460px){{
    {前缀}.trigger:has({前缀}.triggerIcon) {前缀}.triggerLabel{{ {样式({
        '显示':'none',
    })} }}
}}

{前缀}.chevronOpen{{ {样式({'变换':'rotate(180deg)'})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'权限切换按钮样式',
}]
