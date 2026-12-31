'聊天视图的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='chat-view'
前缀=f'[data-dsh-css="{样式模块}"]'

#复杂选择器里 :empty/:has/:not/:is 与 :global 混用，类名按位加前缀
样式文本=f'''
{前缀}.frame{{ {样式({
    '定位':'relative','显示':'flex','弹性方向':'column',
    '最小高度':0,'弹性':'1 1 auto','容器类型':'inline-size',
})} }}

{前缀}.root{{ {样式({
    '定位':'relative','显示':'flex','弹性方向':'column',
    '最小高度':0,'弹性':'1 1 auto',
    '水平溢出':'visible','垂直溢出':'clip',
})} }}

{前缀}.scroll{{ {样式({
    '弹性':'1 1 auto','最小高度':0,'垂直溢出':'auto',
    '内边距':'16px calc(var(--dsh-composer-side-clearance) + 16px)',
    '容器类型':'inline-size',
})} }}

{前缀}.root[data-chat-following-tail] {前缀}.scroll,
:global([data-conversation-scroll]):has({前缀}.root[data-chat-following-tail]){{ {样式({
    '溢出锚点':'none',
})} }}

:global([data-conversation-scroll]) {前缀}.frame,
:global([data-conversation-scroll]) {前缀}.root{{ {样式({
    '弹性':'0 0 auto','最小高度':'auto','高度':'auto',
})} }}

:global([data-conversation-scroll]) {前缀}.scroll{{ {样式({
    '溢出':'visible','弹性':'0 0 auto','最小高度':'auto',
})} }}

{前缀}.column{{ {样式({
    '最大宽度':变量('dsh-chat-content-width'),
    '宽度':'100%','外边距':'0 auto',
    '显示':'flex','弹性方向':'column',
})} }}

/* Message column gap: shared flow spacing */
:is({前缀}.column, :global([data-slot="conversation.chat.flow"])) > :not([hidden]):not({前缀}.flowItem:is(:empty, :has(> [data-slot="conversation.chat.node"]:empty)))
  ~ :not([hidden]):not({前缀}.flowItem:is(:empty, :has(> [data-slot="conversation.chat.node"]:empty))),
{前缀}.column:has(> {前缀}.older) > :global([data-slot="conversation.chat.flow"])
  > :not([hidden]):not({前缀}.flowItem:is(:empty, :has(> [data-slot="conversation.chat.node"]:empty))){{ {样式({
    '上外边距':'var(--dsh-chat-flow-gap, 6px)',
})} }}

{前缀}.flowItem[data-chat-group-part="response"]{{ {样式({
    变量('dsh-chat-flow-gap'):f'12{像素}',
})} }}

:is({前缀}.column, :global([data-slot="conversation.chat.flow"])) > [data-chat-group-part="response"]:not([hidden]):not(:empty)
  + :not([hidden]):not({前缀}.flowItem:is(:empty, :has(> [data-slot="conversation.chat.node"]:empty))):not({前缀}.running){{ {样式({
    变量('dsh-chat-flow-gap'):f'12{像素}',
})} }}

{前缀}.flowItem{{ {样式({'最小宽度':0})} }}

{前缀}.turnSpacer{{ {样式({'高度':0})} }}

{前缀}.column[data-chat-motion] > :not([data-chat-motion]),
{前缀}.column[data-chat-motion] > :global([data-slot="conversation.chat.flow"]) > :not([data-chat-motion]){{ {样式({
    '过渡':f'margin-top {160*毫秒} cubic-bezier(0.4, 0, 0.2, 1)',
})} }}

{前缀}.column[data-input-fold] > :not([data-chat-motion]),
{前缀}.column[data-input-fold] > :global([data-slot="conversation.chat.flow"]) > :not([data-chat-motion]){{ {样式({
    '过渡':'none',
})} }}

@media (prefers-reduced-motion: reduce){{
    {前缀}.column[data-chat-motion] > :not([data-chat-motion]),
    {前缀}.column[data-chat-motion] > :global([data-slot="conversation.chat.flow"]) > :not([data-chat-motion]){{ {样式({
        '过渡':'none',
    })} }}
}}

{前缀}.flowItem[data-chat-flow-kind="turn-process"],
{前缀}.flowItem[data-turn-process-answer],
:is({前缀}.column, :global([data-slot="conversation.chat.flow"])) > [data-chat-flow-kind="turn-process"] + :not([hidden]):not({前缀}.flowItem:is(:empty, :has(> [data-slot="conversation.chat.node"]:empty))):not({前缀}.running){{ {样式({
    变量('dsh-chat-flow-gap'):f'16{像素}',
})} }}

{前缀}.flowItem:is(:empty, :has(> [data-slot="conversation.chat.node"]:empty)){{ {样式({
    '高度':0,
})} }}

{前缀}.callRow{{ {样式({
    '边框圆角':变量('dsw-radius-sm'),
})} }}

{前缀}.hint{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '行高':'calc(18px + var(--dsh-content-font-delta-secondary, 0px))',
})} }}

{前缀}.running{{ {样式({
    '显示':'flex','弹性方向':'column','交叉轴对齐':'flex-start',
    变量('dsh-chat-flow-gap'):f'12{像素}',
    变量('dsw-alias-label-shimmer'):'var(--dsw-alias-label-deep-diving-shimmer)',
    '颜色':变量('dsw-alias-label-deep-diving'),
    '字号':'calc(var(--dsh-content-font-size, 14px) - 2px)',
    '行高':'calc(22px + var(--dsh-content-font-delta, 0px))',
})} }}

/* :nth-last-child(2 of ...) 与多层 :not/:is/:has 混用，前缀已按类名位写入 */
:is({前缀}.column, :global([data-slot="conversation.chat.flow"])) > :nth-last-child(2 of :not([hidden]):not({前缀}.flowItem:is(:empty, :has(> [data-slot="conversation.chat.node"]:empty)))):is(
  {前缀}.flowItem:not([data-chat-flow-kind="user"]):not([data-chat-flow-kind="steering"]):not([data-chat-flow-kind="turn-trigger"]),
  [data-chat-group-key]
) ~ {前缀}.running > {前缀}.runningDivider{{ {样式({
    '显示':'block',
})} }}

{前缀}.runningDivider{{ {样式({
    '显示':'none','宽度':'100%','高度':f'0.5{像素}',
    '外边距':f'8{像素} 0 10{像素}',
    '背景':'color-mix(in srgb, var(--dsw-alias-border-l1) 75%, var(--dsw-alias-border-l2))',
    '指针事件':'none',
})} }}

{前缀}.runningContent{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','最小宽度':0,'间距':f'6{像素}',
})} }}

{前缀}.runningText{{ {样式({
    '最小宽度':0,'数字变体':'tabular-nums',
})} }}

{前缀}.runningIcon{{ {样式({
    '定位':'relative','显示':'inline-flex','弹性':'none',
    '宽度':'calc(14px + var(--dsh-content-font-delta, 0px))',
    '高度':'calc(14px + var(--dsh-content-font-delta, 0px))',
    'contain':'strict','溢出':'hidden',
})} }}

{前缀}.runningWhaleAnimated{{ {样式({'显示':'none'})} }}

/* 上游把鲸形换成一张 PNG 遮罩来做游动动画，那张资源没有迁进本仓库。
   遮罩图取不到时整块元素不可见，而静态鲸已经被藏起来，运行指示会整个消失，
   所以这里只保留静态 SVG，不启用动画分支 */
{前缀}.runningWhaleStill{{ {样式({'显示':'initial'})} }}

{前缀}.openError{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
    '字号':'var(--dsh-content-font-size-secondary, 13px)',
    '行高':'calc(18px + var(--dsh-content-font-delta-secondary, 0px))',
})} }}

{前缀}.older{{ {样式({
    '显示':'flex','主轴对齐':'center',
})} }}

{前缀}.older button{{ {样式({
    '边框':'none','边框圆角':变量('dsw-radius-sm'),
    '内边距':f'4{像素} 12{像素}','字号':f'12{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '背景':变量('dsw-alias-interactive-bg-hover-solid'),
    '光标':'pointer',
})} }}

{前缀}.older button:disabled{{ {样式({
    '光标':'default','不透明度':0.6,
})} }}

{前缀}.toBottomSlot{{ {样式({
    '定位':'absolute','右':0,'下':f'16{像素}','左':0,
    '层叠顺序':8,'高度':0,'显示':'flex','主轴对齐':'flex-end',
    '右内边距':'max(calc(var(--dsh-composer-side-clearance) + 16px), calc((100% - var(--dsh-chat-content-width)) / 2))',
    '指针事件':'none',
})} }}

:global([data-conversation-scroll]) {前缀}.toBottomSlot{{ {样式({
    '定位':'sticky',
    '下':'calc(var(--dsh-composer-height, 152px) + 16px)',
})} }}

{前缀}.toBottom{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'34{像素}','高度':f'34{像素}',
    '上外边距':f'-34{像素}','内边距':0,'边框':0,
    变量('dsw-elevation-stroke-color'):'var(--dsw-alias-border-l3)',
    '边框圆角':f'100{像素}','角形状':'round',
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-button-floating-fill'),
    '盒阴影':变量('dsw-elevation-panel'),
    '光标':'pointer','指针事件':'auto',
})} }}

{前缀}.toBottom:hover{{ {样式({
    '背景':变量('dsw-alias-button-floating-hover'),
})} }}

{前缀}.modalAction{{ {样式({'最小宽度':f'72{像素}'})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'ui-chat-chat-view',
}]
