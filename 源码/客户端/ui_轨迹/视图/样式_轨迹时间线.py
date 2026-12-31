'轨迹时间线的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='trajectory-timeline'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.root{{ {样式({
    '定位':'relative','层叠顺序':1,'隔离':'isolate','弹性':'none',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '用户选择':'none',
})} }}

{前缀}.root :global([role='tooltip']){{ {样式({
    '字体':变量('dsw-font-xxxs-11'),
})} }}

{前缀}.plot{{ {样式({
    '显示':'grid','网格列模板':'44px minmax(0, 1fr)',
    '高度':f'50{像素}','溢出':'hidden',
    '背景':变量('dsw-alias-bg-layer-2'),
})} }}

{前缀}.labels{{ {样式({
    '定位':'relative',
    '右边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '颜色':变量('dsw-alias-label-caption'),
    '字体':变量('dsw-font-xs-13'),
    '字号':f'10{像素}','行高':1,
})} }}

{前缀}.labels span{{ {样式({
    '定位':'absolute','右':f'3{像素}',
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'flex-end',
    '高度':f'8{像素}','文本对齐':'right',
})} }}

{前缀}.labels span:nth-child(1){{ {样式({'上':f'7{像素}'})} }}

{前缀}.labels span:nth-child(2){{ {样式({'上':f'21{像素}'})} }}

{前缀}.labels span:nth-child(3){{ {样式({'上':f'35{像素}'})} }}

{前缀}.track{{ {样式({
    '定位':'relative','溢出':'hidden',
    '光标':'crosshair','触摸动作':'none',
})} }}

{前缀}.track[data-panning='true']{{ {样式({'光标':'grabbing'})} }}

{前缀}.earlierHistory{{ {样式({
    '定位':'absolute','层叠顺序':5,'上':0,'下':0,'左':0,
    '显示':'flex','宽度':f'28{像素}',
    '交叉轴对齐':'center','主轴对齐':'flex-start',
    '外观':'none','盒模型':'border-box',
    '左内边距':f'3{像素}','边框':0,'轮廓':'none',
    '背景':'linear-gradient(to right, var(--dsw-alias-bg-layer-2) 0, var(--dsw-alias-bg-layer-2) 38%, transparent 100%)',
    '颜色':变量('dsw-alias-label-secondary'),
    '字体':变量('dsw-font-xs-13'),'行高':1,
    '不透明度':0.72,'光标':'pointer',
})} }}

{前缀}.earlierHistory:hover{{ {样式({'不透明度':1})} }}

{前缀}.earlierHistory[aria-disabled='true']{{ {样式({'光标':'default'})} }}

{前缀}.earlierHistory:focus-visible{{ {样式({
    '盒阴影':'inset 0 0 0 1px var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
})} }}

{前缀}.empty{{ {样式({
    '定位':'absolute','上':'50%','左':'50%',
    '变换':'translate(-50%, -50%)',
    '颜色':变量('dsw-alias-label-caption'),
    '字体':变量('dsw-font-xs-13'),
})} }}

{前缀}.track:focus-visible{{ {样式({
    '轮廓':'1px solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'-1{像素}',
})} }}

{前缀}.lanes{{ {样式({
    '定位':'absolute','层叠顺序':2,'上':f'7{像素}','下':f'7{像素}',
    '左':'var(--trajectory-domain-left)',
    '宽度':'var(--trajectory-domain-width)',
})} }}

{前缀}.turnBoundaries{{ {样式({
    '定位':'absolute','层叠顺序':3,'上':0,'下':0,
    '左':'var(--trajectory-domain-left)',
    '宽度':'var(--trajectory-domain-width)',
    '指针事件':'none',
})} }}

@media (prefers-reduced-motion: no-preference){{
    {前缀}.lanes[data-animate-viewport='true'],{前缀}.turnBoundaries[data-animate-viewport='true']{{ {样式({
        '过渡':f'left {180*毫秒} ease-out',
    })} }}
}}

{前缀}.turnBoundary{{ {样式({
    '定位':'absolute','上':0,'下':0,
    '左':'var(--trajectory-turn-left)',
    '宽度':f'0.5{像素}',
    '背景':变量('dsw-alias-border-l2'),
})} }}

{前缀}.span{{ {样式({
    '定位':'absolute',
    '上':'calc(var(--trajectory-span-lane) * 14px)',
    '左':'calc(var(--trajectory-span-left) + var(--trajectory-span-gap))',
    '宽度':'max(2px, calc(var(--trajectory-span-width) - var(--trajectory-span-gap) - var(--trajectory-span-gap)))',
    '高度':f'8{像素}','最小宽度':f'2{像素}',
    '边框圆角':f'1{像素}',
    '背景':变量('dsw-alias-label-secondary'),
    '不透明度':0.78,
})} }}

{前缀}.span[data-timeline-span='user']{{ {样式({
    '背景':变量('dsw-alias-state-business-primary'),
})} }}

{前缀}.span[data-timeline-span='context']{{ {样式({
    '背景':'color-mix(in srgb, var(--dsw-alias-state-success-primary) 68%, var(--dsw-alias-label-secondary))',
})} }}

{前缀}.span[data-timeline-span='message']{{ {样式({
    变量('trajectory-assistant-decoding-color'):'color-mix(in srgb, var(--dsw-alias-brand-primary-new-colorprimary-new-color) 60%, var(--dsw-alias-state-error-secondary))',
    变量('trajectory-assistant-ttft-color'):'color-mix(in srgb, var(--trajectory-assistant-decoding-color) 54%, var(--dsw-alias-bg-layer-2))',
    '背景':'var(--trajectory-assistant-decoding-color)',
    '不透明度':1,
})} }}

{前缀}.span[data-timeline-span='message'][data-assistant-timing='true']{{ {样式({
    '背景':'linear-gradient(to right, var(--trajectory-assistant-ttft-color) 0, var(--trajectory-assistant-ttft-color) var(--trajectory-assistant-ttft), var(--trajectory-assistant-decoding-color) var(--trajectory-assistant-ttft), var(--trajectory-assistant-decoding-color) 100%)',
})} }}

{前缀}.span[data-timeline-span='tool'],{前缀}.span[data-timeline-span='subtool']{{ {样式({
    '背景':变量('dsw-alias-state-warn-label'),
    '不透明度':1,
})} }}

{前缀}.span[data-error='true']{{ {样式({
    '背景':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.span[data-equal-duration='true']{{ {样式({
    '宽度':f'8{像素}','最小宽度':f'8{像素}',
})} }}

{前缀}.span[data-selected='false']{{ {样式({'不透明度':0.2})} }}

{前缀}.span[data-hovered='true']:not([data-current='true']){{ {样式({
    '层叠顺序':1,'不透明度':1,
    '盒阴影':'0 0 0 1px var(--dsw-alias-bg-layer-2), 0 0 0 2px color-mix(in srgb, var(--dsw-alias-state-business-primary) 80%, transparent)',
})} }}

{前缀}.span[data-current='true']{{ {样式({
    '层叠顺序':1,'不透明度':1,
    '盒阴影':'0 0 0 1px var(--dsw-alias-bg-layer-2), 0 0 0 2px var(--dsw-alias-state-business-primary)',
})} }}

{前缀}.span[data-search-match='false']{{ {样式({'不透明度':0.14})} }}

{前缀}.selection{{ {样式({
    '定位':'absolute','层叠顺序':1,'上':0,'下':0,
    '左':'var(--trajectory-selection-left)',
    '宽度':'var(--trajectory-selection-width)',
    '最小宽度':f'1{像素}',
    '背景':'color-mix(in srgb, var(--dsw-alias-state-business-primary) 12%, transparent)',
    '盒阴影':'-100vw 0 0 100vw color-mix(in srgb, var(--dsw-alias-bg-layer-1) 58%, transparent), 100vw 0 0 100vw color-mix(in srgb, var(--dsw-alias-bg-layer-1) 58%, transparent)',
    '指针事件':'none',
})} }}

{前缀}.selectionEdges{{ {样式({
    '定位':'absolute','层叠顺序':4,'上':0,'下':0,
    '左':'var(--trajectory-selection-left)',
    '宽度':'var(--trajectory-selection-width)',
    '最小宽度':f'1{像素}',
    '指针事件':'none',
})} }}

{前缀}.hoverLine{{ {样式({
    '定位':'absolute','层叠顺序':4,'上':0,'下':0,
    '左':'clamp(0px, calc(var(--trajectory-hover-left) - 1px), calc(100% - 2px))',
    '宽度':f'2{像素}',
    '背景':变量('dsw-alias-state-business-primary'),
    '指针事件':'none',
})} }}

{前缀}.selectionEdges::before,{前缀}.selectionEdges::after{{ {样式({
    '定位':'absolute','上':0,'下':0,'宽度':f'3{像素}',
    '背景':变量('dsw-alias-state-business-primary'),
    '内容':"''",
})} }}

{前缀}.selectionEdges::before{{ {样式({'左':0})} }}

{前缀}.selectionEdges::after{{ {样式({'右':0})} }}

{前缀}.selectionEdges[data-dragging='true']::before,{前缀}.selectionEdges[data-dragging='true']::after{{ {样式({
    '宽度':f'2{像素}',
})} }}

{前缀}.selection[data-dragging='true']{{ {样式({
    '背景':'color-mix(in srgb, var(--dsw-alias-state-business-primary) 18%, transparent)',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'轨迹时间线样式',
}]
