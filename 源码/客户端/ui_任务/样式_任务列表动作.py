'任务列表动作的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒

__all__=['样式模块','所有样式']

样式模块='job-list'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
{前缀}.trigger{{ {样式({
    '显示':'inline-flex','交叉轴对齐':'center','间距':f'3{像素}',
    '最小高度':f'28{像素}','内边距':f'3{像素} 2{像素}',
    '边框':0,'边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent','颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'12{像素}','行高':f'18{像素}','光标':'pointer',
})} }}

{前缀}.trigger:hover,{前缀}.trigger:focus-visible{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.trigger svg{{ {样式({
    '过渡':f'transform {120*毫秒} ease',
})} }}

{前缀}.triggerOpen{{ {样式({
    '变换':'rotate(180deg)',
})} }}

{前缀}.triggerDot{{ {样式({'弹性':'none'})} }}

{前缀}.count{{ {样式({'外边距':f'0 5{像素}'})} }}

/* 挂到视口并固定，坐标由触发器矩形内联给出；层叠高于右侧栏(最多40)、低于模态(1000) */
{前缀}.menu{{ {样式({
    '定位':'fixed','层叠顺序':100,'盒模型':'border-box',
    '显示':'flex','弹性方向':'column',
    '宽度':f'500{像素}',
    '最大宽度':'min(560px, calc(100vw - 32px))',
    '最大高度':'min(480px, calc(100vh - 140px))',
    '溢出':'hidden',
    变量('dsh-scrollbar-thumb'):'var(--dsw-alias-scrollbar-bg-l2)',
    变量('dsh-scrollbar-thumb-hover'):'var(--dsw-alias-scrollbar-hover-l2)',
    变量('dsw-elevation-stroke-color'):'var(--dsw-alias-border-l1)',
    '盒阴影':变量('dsw-elevation-prominent'),
})} }}

{前缀}.menuBody{{ {样式({
    '显示':'flex','弹性方向':'column','间距':f'1{像素}',
    '最小高度':0,'外边距':0,'内边距':f'4{像素}',
    '溢出':'auto','列表样式':'none',
})} }}

/* 进行中行与已结束尾部上面的分组标题 */
{前缀}.sectionHeader{{ {样式({
    '显示':'flex','交叉轴对齐':'center','主轴对齐':'space-between',
    '外边距':f'4{像素} 4{像素} 1{像素}',
    '内边距':f'4{像素} 0 3{像素}',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'11{像素}','行高':f'16{像素}',
})} }}

/* 首个分组不必再画顶部分割线 */
{前缀}.sectionHeader:first-child{{ {样式({
    '上外边距':0,'上边框':0,
})} }}

/* 已结束分组行上的折叠与清空 */
{前缀}.sectionToggle,{前缀}.sectionClear{{ {样式({
    '显示':'inline-flex','间距':f'3{像素}','交叉轴对齐':'center',
    '内边距':f'2{像素} 4{像素}','边框':0,
    '边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent','颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'11{像素}','行高':f'16{像素}','光标':'pointer',
})} }}

{前缀}.sectionToggle:hover,{前缀}.sectionToggle:focus-visible,{前缀}.sectionClear:hover,{前缀}.sectionClear:focus-visible{{ {样式({
    '背景':变量('dsw-alias-fill-l1'),
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.sectionChevron{{ {样式({
    '变换':'rotate(-90deg)',
    '过渡':f'transform {120*毫秒} ease',
})} }}

{前缀}.sectionChevronOpen{{ {样式({'变换':'none'})} }}

{前缀}.item{{ {样式({
    '显示':'flex','弹性方向':'column',
})} }}

/* 行与可选停止钮；行按钮靠弹性占满宽度，非作业行与原先一致 */
{前缀}.rowLine{{ {样式({
    '显示':'flex','间距':f'6{像素}','交叉轴对齐':'stretch',
})} }}

/* 进行中行做成实心底，压过已结束尾；悬停洗在卡上，控件不逃出填充 */
{前缀}.rowLineLive{{ {样式({
    '内边距':f'4{像素} 8{像素} 4{像素} 2{像素}',
    '边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-fill-l2'),
})} }}

{前缀}.rowLineLive:hover{{ {样式({
    '背景':'color-mix(in srgb, var(--dsw-alias-label-primary) 9%, transparent)',
})} }}

/* 种类徽标与卡同色，在菜单面上才跳出来 */
{前缀}.rowLineLive .kind{{ {样式({
    '背景':变量('dsw-specific-menu'),
})} }}

{前缀}.rowLine .row{{ {样式({
    '弹性':1,'最小宽度':0,
})} }}

/* 悬停洗由卡承担，内行保持透明，避免两层叠上；键盘焦点单独可见 */
{前缀}.rowLineLive .row:hover{{ {样式({
    '背景':'transparent',
})} }}

{前缀}.rowLineLive .row{{ {样式({
    '边框圆角':变量('dsw-radius-sm'),
})} }}

{前缀}.rowLineLive .row:focus-visible{{ {样式({
    '背景':'color-mix(in srgb, var(--dsw-alias-label-primary) 6%, transparent)',
})} }}

/* 进行中行的展开方块：常驻描边，悬停前也读得出是按钮 */
{前缀}.chevronBox{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center',
    '自身交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'20{像素}','高度':f'20{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':变量('dsw-radius-sm'),
    '背景':变量('dsw-specific-menu'),
})} }}

/* 运行中作业的两击停止：同款常驻方块 */
{前缀}.stop{{ {样式({
    '显示':'inline-flex','弹性':'none','交叉轴对齐':'center',
    '自身交叉轴对齐':'center','主轴对齐':'center',
    '宽度':f'20{像素}','高度':f'20{像素}','内边距':0,
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
    '边框圆角':变量('dsw-radius-sm'),
    '背景':变量('dsw-specific-menu'),
    '颜色':变量('dsw-alias-label-secondary'),
    '光标':'pointer',
})} }}

{前缀}.stop:hover,{前缀}.stop:focus-visible{{ {样式({
    '边框颜色':'color-mix(in srgb, var(--dsw-alias-state-error-primary) 45%, transparent)',
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

/* 待确认态拉成危险胶囊，不靠悬停也能读出确认步；令牌与 StateDot 一致 */
{前缀}.stopArmed,{前缀}.stopArmed:hover,{前缀}.stopArmed:focus-visible{{ {样式({
    '间距':f'4{像素}','宽度':'auto','内边距':f'0 7{像素}',
    '边框颜色':'color-mix(in srgb, var(--dsw-alias-state-error-primary) 45%, transparent)',
    '背景':'color-mix(in srgb, var(--dsw-alias-state-error-primary) 12%, transparent)',
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.stopLabel{{ {样式({
    '字号':f'11{像素}','行高':f'18{像素}','空白':'nowrap',
})} }}

{前缀}.stopFailed{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.row{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}',
    '盒模型':'border-box','宽度':'100%','最小高度':f'28{像素}',
    '内边距':f'4{像素} 7{像素}','边框':0,
    '边框圆角':变量('dsw-radius-md'),
    '背景':'transparent','颜色':变量('dsw-alias-label-primary'),
    '字号':f'12{像素}','行高':f'17{像素}',
    '文本对齐':'left','光标':'pointer',
})} }}

{前缀}.row:hover,{前缀}.row:focus-visible{{ {样式({
    '背景':变量('dsw-alias-fill-l1'),
})} }}

/* 无可观测输出的行不可点 */
{前缀}.rowStatic{{ {样式({'光标':'default'})} }}

{前缀}.rowStatic:hover{{ {样式({'背景':'transparent'})} }}

{前缀}.rowSettled{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

/* 进行中行状态点对齐首行文字，不是行中心 */
{前缀}.row .rowDot{{ {样式({'弹性':'none'})} }}

{前缀}.main{{ {样式({
    '显示':'flex','弹性':1,'弹性方向':'column',
    '间距':f'2{像素}','最小宽度':0,
})} }}

{前缀}.primary{{ {样式({
    '显示':'flex','交叉轴对齐':'baseline','间距':f'8{像素}','最小宽度':0,
})} }}

{前缀}.secondary{{ {样式({
    '显示':'flex','交叉轴对齐':'center','间距':f'6{像素}','最小宽度':0,
})} }}

{前缀}.kind{{ {样式({
    '弹性':'none','内边距':f'0 5{像素}',
    '边框圆角':变量('dsw-radius-xs'),
    '背景':变量('dsw-alias-fill-l2'),
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'10{像素}','行高':f'16{像素}',
})} }}

{前缀}.label{{ {样式({
    '弹性':1,'最小宽度':0,'溢出':'hidden',
    '字体族':变量('dsw-font-mono'),
    '空白':'nowrap','文本溢出':'ellipsis',
})} }}

/* 失败任务细节是生产方原文、无界；不加这条会撑宽菜单，而不是像 .label 一样省略 */
{前缀}.status{{ {样式({
    '弹性':'none','最大宽度':'60%','溢出':'hidden',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'10{像素}','行高':f'16{像素}',
    '空白':'nowrap','文本溢出':'ellipsis',
})} }}

{前缀}.duration{{ {样式({
    '弹性':'none','颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'11{像素}','行高':f'18{像素}',
    '数字变体':'tabular-nums',
})} }}

{前缀}.chevron{{ {样式({
    '弹性':'none','颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.chevronOpen{{ {样式({'变换':'rotate(180deg)'})} }}

{前缀}.panel{{ {样式({
    '外边距':f'0 8{像素} 8{像素}',
    #长命令与输出整行换行，不省略也不横滚；输出区固定高度内滚动
    变量('dsl-terminal-command-whitespace'):'pre-wrap',
    变量('dsl-terminal-line-whitespace'):'pre-wrap',
    变量('dsl-terminal-output-max-height'):f'288{像素}',
})} }}

#行已带状态点，面板收回 gutter；覆盖写在卡片自身，因其 gutter 变量声明在卡片上
{前缀}.panel :global([data-terminal]){{ {样式({
    变量('dsl-terminal-gutter'):f'12{像素}',
})} }}

{前缀}.notice{{ {样式({
    '外边距':f'0 8{像素} 6{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'11{像素}','行高':f'16{像素}',
})} }}

{前缀}.noticeError{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'dsh-job-list',
}]
