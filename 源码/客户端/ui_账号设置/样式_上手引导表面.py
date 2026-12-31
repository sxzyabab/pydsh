'上手引导表面的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='上手引导表面'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.onboardingOverlay{{ {样式({
    '定位':'fixed','内嵌':0,'层叠顺序':900,
    '显示':'flex','弹性方向':'column',
    '背景':变量('dsw-alias-bg-base'),'用户选择':'none',
})} }}

html[data-platform='darwin'] {前缀}.onboardingOverlay{{ {样式({
    '背景':'transparent',
})} }}

{前缀}.onboardingOverlay[data-exiting]{{ {样式({
    '动画':f'{样式模块}-onboardingExit {180*毫秒} ease-out forwards',
    '指针事件':'none',
})} }}

@keyframes {样式模块}-onboardingExit{{
    from{{ {样式({'不透明度':1})} }}
    to{{ {样式({'不透明度':0})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.onboardingOverlay[data-exiting]{{ {样式({'动画':'none'})} }}
}}

html[data-platform='darwin'] {前缀}.dragBand{{ {样式({
    '定位':'absolute','内嵌':f'8{像素}','指针事件':'none',
})} }}

{前缀}.onboardingStage{{ {样式({
    '-webkit-app-region':'initial',
    '显示':'flex','弹性':'1','最小高度':'0',
    '主轴对齐':'center','溢出':'auto',
})} }}

{前缀}.onboardingOverlay[inert] {前缀}.dragBand{{ {样式({
    '-webkit-app-region':'no-drag',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'上手引导表面样式',
}]
