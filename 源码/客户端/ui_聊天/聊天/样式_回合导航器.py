'回合导航器的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='turn-navigator'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
/* The rail is a sibling of the clipped transcript, not its descendant. */
{前缀}.slot{{ {样式({
    '定位':'absolute','上':0,'右':0,'左':0,
    '层叠顺序':7,'高度':0,
    '行向内边距':'calc(var(--dsh-composer-side-clearance) + 16px)',
    '容器类型':'inline-size',
    '指针事件':'none',
})} }}

:global([data-conversation-scroll]) {前缀}.slot{{ {样式({
    '定位':'sticky',
})} }}

{前缀}.frame{{ {样式({
    变量('turn-rail-band'):'calc(var(--dsh-conversation-viewport-height, 100dvh) - var(--dsh-composer-height, 152px))',
    变量('turn-preview-height'):f'100{像素}',
    '定位':'absolute',
    '上':'calc(var(--turn-rail-band) / 2)',
    '右':f'12{像素}','宽度':f'28{像素}',
    '最大高度':'min(max(0px, calc(var(--turn-rail-band) - 64px)), 420px)',
    'contain':'layout','光标':'pointer','指针事件':'auto',
    '变换':'translateY(-50%)',
})} }}

{前缀}.scroller{{ {样式({
    '定位':'relative','最大高度':'inherit','垂直溢出':'auto',
    '过度滚动行为':'contain','滚动条宽度':'none',
})} }}

{前缀}.scroller::-webkit-scrollbar{{ {样式({'显示':'none'})} }}

{前缀}.fadeTop{{ {样式({
    '遮罩图像':'linear-gradient(to bottom, transparent 0, #000 24px, #000 100%)',
})} }}

{前缀}.fadeBottom{{ {样式({
    '遮罩图像':'linear-gradient(to bottom, #000 0, #000 calc(100% - 24px), transparent 100%)',
})} }}

{前缀}.fadeTop.fadeBottom{{ {样式({
    '遮罩图像':'linear-gradient(to bottom, transparent 0, #000 24px, #000 calc(100% - 24px), transparent 100%)',
})} }}

{前缀}.marks{{ {样式({'定位':'relative'})} }}

{前缀}.mark{{ {样式({
    '定位':'absolute','上':0,'右':0,'左':0,'高度':f'10{像素}',
    '内边距':0,'边框':0,'边框圆角':f'8{像素}',
    '背景':'transparent','光标':'pointer',
})} }}

{前缀}.mark::before{{ {样式({
    '定位':'absolute','上':'50%','右':0,
    '宽度':f'20{像素}','高度':f'2{像素}','边框圆角':f'2{像素}',
    '背景':变量('dsw-alias-border-l4'),'内容':"''",
    '变换':'translateY(-50%) scaleX(0.6)',
    '变换原点':'right center',
    '过渡':f'transform {140*毫秒} ease, background-color {140*毫秒} ease',
})} }}

{前缀}.markUnloaded::before{{ {样式({
    '变换':'translateY(-50%) scaleX(0.4)','不透明度':0.6,
})} }}

{前缀}.markPreview::before{{ {样式({
    '变换':'translateY(-50%) scaleX(0.9)',
    '背景':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.markBusy::before{{ {样式({
    '动画':f'{样式模块}-dsh-turn-mark-busy 1s ease-in-out infinite',
})} }}

{前缀}.markActive::before{{ {样式({
    '变换':'translateY(-50%) scaleX(1)',
    '背景':变量('dsw-alias-label-primary'),
})} }}

{前缀}.mark:focus-visible::before{{ {样式({
    '变换':'translateY(-50%) scaleX(1)',
    '背景':'var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
})} }}

{前缀}.mark:focus-visible{{ {样式({'轮廓':'none'})} }}

{前缀}.mark:focus-visible::after{{ {样式({
    '定位':'absolute','内嵌':'0 0 0 auto','宽度':f'20{像素}',
    '边框圆角':'inherit',
    '轮廓':'1px solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'-1{像素}','内容':"''",
})} }}

{前缀}.preview{{ {样式({
    '定位':'absolute',
    '上':'clamp(0px, calc(var(--turn-preview-center) - var(--turn-preview-height) / 2), calc(100% - var(--turn-preview-height)))',
    '右':'calc(100% + 10px)','盒模型':'border-box',
    '宽度':'min(300px, calc(100cqw - 120px))',
    '最大高度':变量('turn-preview-height'),'溢出':'hidden',
    '内边距':f'10{像素} 12{像素}','边框':0,
    '边框圆角':变量('dsw-radius-lg'),
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-bg-layer-1'),
    '盒阴影':变量('dsw-elevation-panel'),
    '指针事件':'none',
    '动画':f'{样式模块}-dsh-turn-preview-enter {120*毫秒} ease-out',
    '过渡':f'top {140*毫秒} cubic-bezier(0.2, 0.8, 0.2, 1)',
})} }}

{前缀}.previewPrompt,{前缀}.previewResponse{{ {样式({
    '显示':'-webkit-box','溢出':'hidden','-webkit-box-orient':'vertical',
})} }}

{前缀}.previewPrompt{{ {样式({
    '字体':变量('dsw-font-xs-strong-13'),'-webkit-line-clamp':1,
})} }}

{前缀}.previewResponse{{ {样式({
    '上外边距':f'4{像素}',
    '颜色':变量('dsw-alias-label-caption'),
    '字体':变量('dsw-font-xxs-12'),'-webkit-line-clamp':3,
})} }}

@keyframes {样式模块}-dsh-turn-preview-enter{{
    from{{ {样式({'不透明度':0,'变换':f'translateX(4{像素})'})} }}
    to{{ {样式({'不透明度':1,'变换':'translateX(0)'})} }}
}}

@keyframes {样式模块}-dsh-turn-mark-busy{{
    0%, 100%{{ {样式({'不透明度':1})} }}
    50%{{ {样式({'不透明度':0.35})} }}
}}

@container (max-width: 900px){{
    {前缀}.frame{{ {样式({'显示':'none'})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.frame,{前缀}.scroller,{前缀}.mark::before,{前缀}.markBusy::before,{前缀}.preview{{ {样式({
        '过渡':'none','动画':'none','滚动行为':'auto',
    })} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'ui-chat-turn-navigator',
}]
