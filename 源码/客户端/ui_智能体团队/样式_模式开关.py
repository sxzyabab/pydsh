'团队开关徽标的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,像素

__all__=['样式模块','所有样式']

样式模块='agent-team-mode'
前缀=f'[data-dsh-css="{样式模块}"]'

#与同排的模式控件共用紧凑几何，开启时用业务色标出
样式文本=f'''
{前缀}.wrap{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'6{像素}',
})} }}

{前缀}.chip{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'4{像素}',
    '高度':f'28{像素}','内边距':f'0 8{像素}',
    '边框':'none','边框圆角':'var(--dsw-radius-sm)',
    '背景':'transparent',
    '颜色':'var(--dsw-alias-label-tertiary)',
    '字体':'inherit',
    '字号':f'13{像素}','字重':500,'行高':f'20{像素}',
    '光标':'pointer',
})} }}

{前缀}.chip[aria-pressed="true"]{{ {样式({
    '背景':'var(--dsw-alias-state-business-tertiary)',
    '颜色':'var(--dsw-alias-state-business-primary)',
})} }}

@media (hover: hover){{
    {前缀}.chip:hover:not(:disabled){{ {样式({
        '背景':'var(--dsw-alias-interactive-bg-hover)',
    })} }}
    {前缀}.chip[aria-pressed="true"]:hover:not(:disabled){{ {样式({
        '背景':'color-mix(in srgb, var(--dsw-alias-state-business-tertiary), var(--dsw-alias-state-business-primary) 6%)',
    })} }}
}}

{前缀}.chip:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'2{像素}',
})} }}

{前缀}.chip:disabled{{ {样式({
    '不透明度':0.6,'光标':'default',
})} }}

{前缀}.state{{ {样式({'字重':400})} }}

{前缀}.error{{ {样式({
    '颜色':'var(--dsw-alias-state-error-primary)',
    '字号':f'12{像素}','行高':f'18{像素}',
    '溢出换行':'anywhere',
})} }}'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'智能体团队模式开关样式',
}]
