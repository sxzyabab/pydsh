'会话面板的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='session-panel'
前缀=f'[data-dsh-css="{样式模块}"]'
进场名=f'{样式模块}-dsh-session-panel-enter'
退场名=f'{样式模块}-dsh-session-panel-exit'

样式文本=f'''
/* 侧栏层继承滚动口高度与输入栏高度，并发布 --dsh-chat-aside-gutter */
:global([data-conversation-content]),
{前缀}.panel,
{前缀}.dockProbe{{ {样式({
    变量('panel-clear'):f'40{像素}',
    变量('panel-edge'):f'8{像素}',
    变量('panel-min-width'):f'300{像素}',
})} }}

@property --dsh-session-panel-reserve-room{{
    syntax: '<length>';
    inherits: true;
    initial-value: 0px;
}}

:global([data-conversation-content]){{
    --dsh-session-panel-reserve-room: clamp(
        0px,
        calc((var(--dsh-chat-end-reserve-max, 0px) - var(--panel-clear) - var(--panel-edge) - var(--panel-min-width)) * 10000000 + 1px),
        1px
    );
}}

:global([data-slot='conversation.chat.flow']){{
    --dsh-session-panel-reserve-room: initial;
}}

:global([data-conversation-content]):has({前缀}.dockProbe[data-session-panel-reserve]){{
    --dsh-chat-end-reserve: calc(var(--panel-clear) + var(--panel-edge) + var(--panel-min-width));
}}

{前缀}.panel{{ {样式({
    '定位':'absolute','上':f'12{像素}','右':变量('panel-edge'),
    '盒模型':'border-box',
    '宽度':'clamp(var(--panel-min-width), calc(var(--dsh-chat-aside-gutter, 0px) - var(--panel-clear) - var(--panel-edge)), 360px)',
    '最大高度':'calc(var(--dsh-conversation-viewport-height, 100dvh) - var(--dsh-composer-height, 152px) - 24px)',
    '垂直溢出':'auto','过度滚动行为':'contain',
    '滚动条槽':'stable',
    变量('dsh-scrollbar-thumb'):'var(--dsw-alias-scrollbar-bg-l2)',
    变量('dsh-scrollbar-thumb-hover'):'var(--dsw-alias-scrollbar-hover-l2)',
    变量('dsh-scrollbar-track-margin'):f'12{像素}',
    '内边距':'6px calc(8px - 2px - var(--dsh-scrollbar-width)) 6px 8px',
    '边框':0,'右边框':f'2{像素} solid transparent',
    '边框圆角':变量('dsw-radius-lg'),
    '颜色':变量('dsw-alias-label-primary'),
    '背景':变量('dsw-alias-bg-layer-1'),
    '盒阴影':变量('dsw-elevation-panel'),
    '指针事件':'auto',
})} }}

{前缀}.panel[data-session-panel-motion='enter']{{ {样式({
    '动画':f'{进场名} {160*毫秒} cubic-bezier(0.4, 0, 0.2, 1)',
})} }}

{前缀}.panel[data-session-panel-motion='exit']{{ {样式({
    '动画':f'{退场名} {160*毫秒} cubic-bezier(0.4, 0, 0.2, 1) forwards',
    '指针事件':'none',
})} }}

:global([data-conversation-content]):has({前缀}.dockProbe[data-session-panel-moving]){{
    --dsh-chat-end-reserve-transition: 160ms cubic-bezier(0.4, 0, 0.2, 1);
}}

{前缀}.panel[data-session-panel='overlay']{{ {样式({
    '宽度':'min(280px, calc(100% - 2 * var(--panel-edge)))',
    '盒阴影':变量('dsw-elevation-prominent'),
})} }}

{前缀}.dockProbe{{ {样式({
    '定位':'absolute','上':0,'右':0,
    '宽度':'max(calc(var(--dsh-chat-aside-gutter, 0px) - var(--panel-clear) - var(--panel-edge) - var(--panel-min-width) + 1px), var(--dsh-session-panel-reserve-room))',
    '最大宽度':f'1{像素}','高度':0,'可见性':'hidden','指针事件':'none',
})} }}

{前缀}.section{{ {样式({
    '定位':'relative','内边距':f'4{像素} 0 6{像素}',
    变量('section-head-cursor'):'auto',
    变量('section-grip-opacity'):0,
    变量('section-trailing-visibility'):'visible',
})} }}

{前缀}.section[data-dragging]{{ {样式({'不透明度':0.5})} }}

{前缀}.section[data-drop-target]::after{{ {样式({
    '定位':'absolute','右':f'6{像素}','左':f'6{像素}',
    '高度':f'2{像素}','边框圆角':f'1{像素}',
    '背景':变量('dsw-alias-state-business-primary'),
    '内容':"''",'指针事件':'none',
})} }}

{前缀}.section[data-drop-target='before']::after{{ {样式({'上':f'-1{像素}'})} }}

{前缀}.section[data-drop-target='after']::after{{ {样式({'下':f'-2{像素}'})} }}

{前缀}.dragPreview{{ {样式({
    '边框圆角':变量('dsw-radius-sm'),
    '背景':变量('dsw-alias-bg-layer-1'),
})} }}

{前缀}.section:has(> .body > [data-slot]:empty),
{前缀}.section:has(> .body > [data-slot] > [data-slot]:only-child:empty){{ {样式({
    '显示':'none',
})} }}

{前缀}.section:not(:has(> .body > [data-slot]:empty), :has(> .body > [data-slot] > [data-slot]:only-child:empty))
  ~ {前缀}.section:not(:has(> .body > [data-slot]:empty), :has(> .body > [data-slot] > [data-slot]:only-child:empty)){{ {样式({
    '上外边距':f'2{像素}','上内边距':f'8{像素}',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.head{{ {样式({
    '定位':'relative','显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '最小高度':f'24{像素}','内边距':f'0 6{像素}',
    '光标':变量('section-head-cursor'),
})} }}

{前缀}.section:nth-child(
  n + 2 of {前缀}.section:has(> .head > .grip):not(:has(> .body > [data-slot]:empty), :has(> .body > [data-slot] > [data-slot]:only-child:empty))
),
{前缀}.section:nth-last-child(
  n + 2 of {前缀}.section:has(> .head > .grip):not(:has(> .body > [data-slot]:empty), :has(> .body > [data-slot] > [data-slot]:only-child:empty))
){{ {样式({
    变量('section-head-cursor'):'grab',
    变量('section-grip-opacity'):1,
    变量('section-trailing-visibility'):'hidden',
})} }}

{前缀}.title{{ {样式({
    '弹性':'0 1 auto','最小宽度':0,'外边距':0,'溢出':'hidden',
    '颜色':变量('dsw-alias-label-secondary'),
    '字体':变量('dsw-font-xxs-12'),'字重':500,
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.actions{{ {样式({
    '显示':'inline-flex','弹性':'1 1000 0','交叉轴对齐':'center',
    '主轴对齐':'flex-end','间距':f'2{像素}','最小宽度':0,'溢出':'hidden',
})} }}

{前缀}.actions:has(> [data-slot]:empty){{ {样式({'显示':'none'})} }}

{前缀}.grip{{ {样式({
    '定位':'absolute','上':0,'右':f'2{像素}',
    '显示':'inline-flex','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'24{像素}','高度':f'24{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '不透明度':0,'指针事件':'none',
})} }}

{前缀}.section[data-dragging] .grip{{ {样式({'不透明度':1})} }}

{前缀}.section[data-dragging] > .head > .actions{{ {样式({'可见性':'hidden'})} }}

@media (hover: hover){{
    {前缀}.head:hover > .grip{{ {样式({
        '不透明度':变量('section-grip-opacity'),
    })} }}

    {前缀}.head:hover:has(> .grip) > .actions{{ {样式({
        '可见性':变量('section-trailing-visibility'),
    })} }}
}}

@keyframes {进场名}{{
    from{{ opacity: 0; transform: translateX(var(--panel-edge)); }}
    to{{ opacity: 1; transform: translateX(0); }}
}}

@keyframes {退场名}{{
    from{{ opacity: 1; transform: translateX(0); }}
    to{{ opacity: 0; transform: translateX(var(--panel-edge)); }}
}}

{前缀}.panel :where([data-session-panel-row]){{ {样式({
    '定位':'relative','显示':'flex','交叉轴对齐':'center','间距':f'8{像素}',
    '盒模型':'border-box','最小宽度':0,'最小高度':f'28{像素}',
    '内边距':f'0 6{像素}','边框圆角':变量('dsw-radius-sm'),
    '颜色':变量('dsw-alias-label-primary'),
    '字体':变量('dsw-font-xs-13'),
})} }}

{前缀}.panel :where([data-session-panel-row] > [data-row-part='body']){{ {样式({
    '显示':'flex','弹性':'1 1 auto','交叉轴对齐':'center','间距':f'8{像素}',
    '最小宽度':0,'高度':f'28{像素}',
})} }}

{前缀}.panel :where([data-session-panel-row] > button[data-row-part='body']){{ {样式({
    '外边距':0,'内边距':0,'边框':0,'颜色':'inherit',
    '背景':'transparent','字体':'inherit','文本对齐':'start','光标':'pointer',
})} }}

{前缀}.panel :where([data-session-panel-row] > button[data-row-part='body'])::after{{ {样式({
    '定位':'absolute','内嵌':0,'边框圆角':'inherit','内容':"''",
})} }}

{前缀}.panel :where([data-session-panel-row] > button[data-row-part='body']:focus-visible){{ {样式({
    '轮廓':'none',
})} }}

{前缀}.panel :where([data-session-panel-row]:has(> button[data-row-part='body']:focus-visible)){{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'-2{像素}',
})} }}

{前缀}.panel :where([data-session-panel-row] [data-row-part='icon']){{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'16{像素}','高度':f'16{像素}',
})} }}

{前缀}.panel :where([data-session-panel-row] [data-row-part='icon']) svg{{ {样式({
    '宽度':f'16{像素}','高度':f'16{像素}',
})} }}

{前缀}.panel :where([data-session-panel-row] [data-row-part='content']){{ {样式({
    '弹性':'1 1 auto','最小宽度':0,'溢出':'hidden',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.panel :where([data-session-panel-row] > [data-row-part='body']:has([data-row-part='detail'])){{ {样式({
    '交叉轴对齐':'flex-start','高度':'auto','内边距':f'4{像素} 0',
})} }}

{前缀}.panel :where([data-session-panel-row] > [data-row-part='body']:has([data-row-part='detail']) > [data-row-part='icon']){{ {样式({
    '高度':f'20{像素}',
})} }}

{前缀}.panel :where([data-session-panel-row] [data-row-part='lines']){{ {样式({
    '显示':'flex','弹性':'1 1 auto','弹性方向':'column','最小宽度':0,
})} }}

{前缀}.panel :where([data-session-panel-row] [data-row-part='detail']){{ {样式({
    '最小宽度':0,'溢出':'hidden',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}','行高':f'17{像素}',
    '文本溢出':'ellipsis','空白':'nowrap',
})} }}

{前缀}.panel :where([data-session-panel-row] > [data-row-part='trailing'], [data-session-panel-row] > [data-row-part='menu']){{ {样式({
    '定位':'relative','层叠顺序':1,'显示':'inline-flex',
    '弹性':'none','交叉轴对齐':'center','间距':f'4{像素}',
})} }}

{前缀}.panel :where([data-session-panel-row] > [data-row-part='trailing']){{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.panel :where([data-session-panel-row] > [data-row-part='menu']){{ {样式({
    '主轴对齐':'center','宽度':f'16{像素}',
})} }}

{前缀}.panel :where([data-session-panel-row] > [data-row-part='menu']:empty){{ {样式({
    '显示':'none',
})} }}

{前缀}.panel :where([data-session-panel-row] > [data-row-part='menu']) button{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'24{像素}','高度':f'24{像素}','外边距':f'-4{像素}',
    '内边距':0,'边框':0,'边框圆角':变量('dsw-radius-xs'),
    '背景':'transparent','颜色':变量('dsw-alias-label-tertiary'),'光标':'pointer',
})} }}

{前缀}.panel :where([data-session-panel-row] > [data-row-part='menu']) button:focus-visible{{ {样式({
    '轮廓偏移':f'-2{像素}',
})} }}

@media (hover: hover){{
    {前缀}.panel :where([data-session-panel-row]:has(> button[data-row-part='body'], > [data-row-part='menu']:not(:empty)):hover){{ {样式({
        '背景':变量('dsw-alias-interactive-bg-hover'),
    })} }}

    {前缀}.panel :where([data-session-panel-row] > [data-row-part='menu']){{ {样式({
        '不透明度':0,
    })} }}

    {前缀}.panel :where([data-session-panel-row]:hover > [data-row-part='menu'], [data-session-panel-row]:focus-within > [data-row-part='menu']){{ {样式({
        '不透明度':1,
    })} }}

    {前缀}.panel :where([data-session-panel-row] > [data-row-part='menu']) button:hover{{ {样式({
        '颜色':变量('dsw-alias-label-primary'),
    })} }}
}}

{前缀}.panel :where([data-session-panel-row]:has(> [data-row-part='menu'] [aria-expanded='true'])){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.panel :where([data-session-panel-row] > [data-row-part='menu']:has([aria-expanded='true'])){{ {样式({
    '不透明度':1,
})} }}

{前缀}.panel :where([data-session-panel-row] > [data-row-part='menu']) button[aria-expanded='true']{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.panel :where([data-session-panel-row]:has(> button[data-row-part='body']:active)){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-active'),
})} }}

{前缀}.panel :where([data-session-panel-row='fold']){{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体':变量('dsw-font-xxs-12'),
    '数字变体':'tabular-nums',
})} }}

{前缀}.panel :where([data-session-panel-row='fold'] [data-row-part='icon']) svg{{ {样式({
    '宽度':f'14{像素}','高度':f'14{像素}',
})} }}

{前缀}.panel :where([data-session-panel-row='fold']:has(> button:focus-visible)){{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

@media (hover: hover){{
    {前缀}.panel :where([data-session-panel-row='fold']:hover){{ {样式({
        '颜色':变量('dsw-alias-label-secondary'),
    })} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'会话面板样式',
}]
