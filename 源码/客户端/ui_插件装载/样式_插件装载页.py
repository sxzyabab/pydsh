'组件的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒,视口宽,视口高,度

__all__=['样式模块','所有样式']

样式模块='plugin-manager-page'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
/* Plugin manager page: a centred column with its header, notices, and the package cards. */
{前缀}.page{{ {样式({
    '显示':'flex',
    '弹性方向':'column',
    '交叉轴对齐':'center',
    '间距':f'32{像素}',
    '盒模型':'border-box',
    '高度':'100%',
    '溢出':'auto',
    '内边距':f'28{像素} clamp(24{像素}, 4{视口宽}, 48{像素}) 48{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.page > *{{ {样式({
    '宽度':'100%',
    '最大宽度':f'960{像素}',
})} }}

{前缀}.pageHead{{ {样式({
    '显示':'flex',
    '交叉轴对齐':'flex-start',
    '主轴对齐':'space-between',
    '间距':f'16{像素}',
})} }}

{前缀}.pageTitle{{ {样式({
    '外边距':0,
    '字号':f'20{像素}',
    '字重':500,
    '行高':f'28{像素}',
})} }}

{前缀}.pageIntro{{ {样式({
    '外边距':f'4{像素} 0 0',
    '字号':f'13{像素}',
    '行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.toolbar{{ {样式({
    '显示':'flex',
    '交叉轴对齐':'center',
    '主轴对齐':'flex-end',
    '间距':f'16{像素}',
})} }}

{前缀}.status,{前缀}.failure p,{前缀}.empty{{ {样式({
    '外边距':0,
    '字号':f'13{像素}',
    '行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.failure{{ {样式({
    '显示':'flex',
    '交叉轴对齐':'center',
    '间距':f'10{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.banner{{ {样式({
    '外边距':0,
    '内边距':f'8{像素} 12{像素}',
    '边框圆角':f'10{像素}',
    '字号':f'12{像素}',
    '行高':f'18{像素}',
    '背景':'color-mix(in srgb, var(--dsw-alias-state-warn-primary) 12%, transparent)',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.group{{ {样式({
    '显示':'flex',
    '弹性方向':'column',
    '间距':f'8{像素}',
})} }}

{前缀}.groupHead{{ {样式({
    '显示':'flex',
    '交叉轴对齐':'baseline',
    '间距':f'8{像素}',
})} }}

{前缀}.groupTitle{{ {样式({
    '外边距':0,
    '字号':f'14{像素}',
    '行高':f'22{像素}',
    '字重':500,
})} }}

{前缀}.count{{ {样式({
    '字号':f'14{像素}',
    '颜色':变量('dsw-alias-label-caption'),
    '数字变体':'tabular-nums',
})} }}

/* The group's explanation, folded behind a hover/focus tooltip. */
{前缀}.groupInfo{{ {样式({
    '显示':'inline-flex',
    '交叉轴对齐':'center',
    '自身交叉轴对齐':'center',
    '颜色':变量('dsw-alias-label-caption'),
})} }}

{前缀}.groupInfo:hover,{前缀}.groupInfo:focus-visible{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

/* Center the status label geometrically: beside larger titles the capsule's line-box offset shows. */
{前缀}.statusTag{{ {样式({
    '高度':f'20{像素}',
    '内边距':f'0 8{像素}',
    '行高':1,
})} }}

/* The package an install just enabled: a ring that fades while the list scrolls to it. */
{前缀}.card[data-plugin-highlight]{{ {样式({
    '动画':f'plugin-manager-page-dsh-plugin-highlight 2400{毫秒} ease-out',
})} }}

@keyframes plugin-manager-page-dsh-plugin-highlight{{
    0%,
  55%{{ {样式({
    '盒阴影':'0 0 0 2px var(--dsw-alias-state-business-primary)',
})} }}
    100%{{ {样式({
    '盒阴影':'0 0 0 0 transparent',
})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.card[data-plugin-highlight]{{ {样式({
    '动画':'none',
    '盒阴影':'0 0 0 2px var(--dsw-alias-state-business-primary)',
})} }}
}}

{前缀}.iconButton:focus-visible{{ {样式({
    '轮廓':f'2{像素} solid var(--dsw-alias-brand-primary)',
    '轮廓偏移':f'1{像素}',
})} }}

{前缀}.cards{{ {样式({
    '外边距':0,
    '内边距':0,
    '列表样式':'none',
})} }}

{前缀}.cards{{ {样式({
    '显示':'flex',
    '弹性方向':'column',
    '间距':f'2{像素}',
})} }}

/* The hover surface reaches 8px past the content on both sides while the
     row's content stays aligned with the page header. */
/* The page itself scrolls on the base surface. Anything that scrolls inside
     a card draws the l2 thumb (ui-theme styles/scrollbar.css rebinding contract). */
{前缀}.card{{ {样式({
    '最小宽度':0,
    '外边距':f'0 -8{像素}',
    '边框圆角':f'12{像素}',
    变量('dsh-scrollbar-thumb'):变量('dsw-alias-scrollbar-bg-l2'),
    变量('dsh-scrollbar-thumb-hover'):变量('dsw-alias-scrollbar-hover-l2'),
})} }}

{前缀}.cardHead{{ {样式({
    '显示':'flex',
    '交叉轴对齐':'center',
    '间距':f'14{像素}',
    '内边距':f'8{像素}',
})} }}

/* The same hairline frame as the component rows below. */
{前缀}.cardIcon{{ {样式({
    '显示':'inline-flex',
    '弹性':'none',
    '交叉轴对齐':'center',
    '主轴对齐':'center',
    '宽度':f'48{像素}',
    '高度':f'48{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':f'10{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.cardMain{{ {样式({
    '弹性':1,
    '最小宽度':0,
    '显示':'flex',
    '弹性方向':'column',
    '间距':f'4{像素}',
})} }}

{前缀}.titleRow{{ {样式({
    '显示':'flex',
    '交叉轴对齐':'center',
    '弹性换行':'wrap',
    '间距':f'8{像素}',
    '最小宽度':0,
})} }}

{前缀}.cardTitle{{ {样式({
    '字号':f'14{像素}',
    '行高':f'20{像素}',
    '字重':500,
    '溢出':'hidden',
    '文本溢出':'ellipsis',
    '空白':'nowrap',
})} }}

/*
 * A package card opens its page: the title button stretches over the whole
 * card, and the controls at the card's end sit above that stretch, so the
 * switch and the Add to… menu keep their own clicks.
 */
{前缀}.cardLink{{ {样式({
    '定位':'relative',
})} }}

{前缀}.cardLink:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

{前缀}.cardOpen{{ {样式({
    '最大宽度':'100%',
    '内边距':0,
    '边框':0,
    '背景':'transparent',
    '颜色':'inherit',
    '字体':'inherit',
    '字重':500,
    '文本对齐':'left',
    '光标':'pointer',
})} }}

{前缀}.cardOpen::after{{ {样式({
    '内容':"''",
    '定位':'absolute',
    '内嵌':0,
    '边框圆角':f'12{像素}',
})} }}

{前缀}.cardOpen:focus-visible{{ {样式({
    '轮廓':'none',
})} }}

{前缀}.cardOpen:focus-visible::after{{ {样式({
    '轮廓':f'2{像素} solid var(--dsw-alias-brand-primary)',
    '轮廓偏移':f'2{像素}',
})} }}

{前缀}.cardDesc{{ {样式({
    '字号':f'13{像素}',
    '行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '显示':'-webkit-box',
    '-webkit-box-orient':'vertical',
    '-webkit-line-clamp':1,
    '溢出':'hidden',
})} }}

{前缀}.cardEnd{{ {样式({
    '定位':'relative',
    '层叠顺序':1,
    '显示':'inline-flex',
    '弹性':'none',
    '交叉轴对齐':'center',
    '间距':f'8{像素}',
})} }}

/* The toolbar's icon action, round like the message-row actions. */
{前缀}.iconButton{{ {样式({
    '显示':'inline-flex',
    '交叉轴对齐':'center',
    '主轴对齐':'center',
    '宽度':f'28{像素}',
    '高度':f'28{像素}',
    '边框':0,
    '边框圆角':f'28{像素}',
    '背景':'transparent',
    '颜色':变量('dsw-alias-label-caption'),
    '光标':'pointer',
})} }}

{前缀}.iconButton:hover:not(:disabled){{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.iconButton:disabled{{ {样式({
    '不透明度':0.5,
    '光标':'default',
})} }}

{前缀}.iconWrap{{ {样式({
    '显示':'inline-flex',
})} }}

/* The destructive text action in a card body: red ink inside a 30% red frame,
   and the outline hover rebinds to a red wash instead of the gray one. */
{前缀}.danger{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
    '边框颜色':'color-mix(in srgb, var(--dsw-alias-state-error-primary) 30%, transparent)',
    变量('dsw-alias-interactive-bg-hover'):'color-mix(in srgb, var(--dsw-alias-state-error-primary) 8%, transparent)',
})} }}

/* Retry, uninstall, and the switch at the end of the page's head. */
{前缀}.detailActions{{ {样式({
    '显示':'flex',
    '弹性':'none',
    '交叉轴对齐':'center',
    '间距':f'16{像素}',
})} }}

{前缀}.actions{{ {样式({
    '显示':'flex',
    '交叉轴对齐':'center',
    '间距':f'16{像素}',
})} }}

/* The delete of a row the person added: red on its own, not only on hover. */
{前缀}.deleteButton{{ {样式({
    '显示':'inline-flex',
    '交叉轴对齐':'center',
    '主轴对齐':'center',
    '宽度':f'28{像素}',
    '高度':f'28{像素}',
    '边框':0,
    '边框圆角':f'8{像素}',
    '背景':'transparent',
    '颜色':变量('dsw-alias-state-error-primary'),
    '光标':'pointer',
})} }}

{前缀}.deleteButton:hover:not(:disabled){{ {样式({
    '背景':'var(--dsw-alias-interactive-bg-hover-danger, var(--dsw-alias-interactive-bg-hover))',
})} }}

{前缀}.deleteButton:disabled{{ {样式({
    '不透明度':0.5,
    '光标':'default',
})} }}

{前缀}.deleteButton:focus-visible{{ {样式({
    '轮廓':f'2{像素} solid var(--dsw-alias-brand-primary)',
    '轮廓偏移':f'1{像素}',
})} }}

/* The Host's captured tail, when no output streamed, keeps its lines. */
{前缀}.reason{{ {样式({
    '外边距':0,
    '字号':f'12{像素}',
    '行高':f'18{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),
    '溢出换行':'anywhere',
    '空白':'pre-wrap',
})} }}

{前缀}.partsHead .subLabel{{ {样式({
    '外边距':0,
})} }}

{前缀}.partsFilter{{ {样式({
    '宽度':f'200{像素}',
})} }}

{前缀}.partsFilter:focus-visible{{ {样式({
    '轮廓':f'2{像素} solid var(--dsw-alias-brand-primary)',
    '轮廓偏移':f'1{像素}',
})} }}

/* Wider than the default dialog: pnpm's lines are long, and the terminal keeps them unwrapped. The card never
   outgrows the viewport; the running screens scroll inside it so the head's controls stay reachable. */
{前缀}.installDialog{{ {样式({
    '宽度':f'min(600{像素}, 100%)',
    '最大高度':f'calc(100{视口高} - 48{像素})',
})} }}

{前缀}.installBody{{ {样式({
    '显示':'flex',
    '弹性方向':'column',
    '间距':f'12{像素}',
    '最小宽度':0,
})} }}

/* Where pnpm installs: the profile directory the first run names. */
{前缀}.installLocation{{ {样式({
    '外边距':0,
    '字号':f'12{像素}',
    '行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '溢出换行':'anywhere',
})} }}

{前缀}.installField{{ {样式({
    '显示':'flex',
    '弹性方向':'column',
    '间距':f'6{像素}',
    '字号':f'13{像素}',
})} }}

{前缀}.installField input[type='text']{{ {样式({
    '高度':f'36{像素}',
    '内边距':f'0 12{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':f'10{像素}',
    '背景':变量('dsw-alias-bg-layer-3'),
    '字体':'inherit',
    '字号':f'13{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.installField input[aria-invalid='true']{{ {样式({
    '边框颜色':变量('dsw-alias-state-error-primary'),
})} }}

/* The guide under the field: opened by a text button, it says what an ID is and shows the three forms with examples. */
{前缀}.guideToggle{{ {样式({
    '显示':'inline-flex',
    '交叉轴对齐':'center',
    '自身交叉轴对齐':'flex-start',
    '间距':f'4{像素}',
    '内边距':0,
    '边框':0,
    '背景':'none',
    '字体':'inherit',
    '字号':f'12.5{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '光标':'pointer',
})} }}

{前缀}.guideToggle:hover{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.guideChevron{{ {样式({
    '过渡':f'transform 160{毫秒} ease',
})} }}

{前缀}.guideToggle[aria-expanded='true'] .guideChevron{{ {样式({
    '变换':f'rotate(180{度})',
})} }}

{前缀}.guide{{ {样式({
    '显示':'flex',
    '弹性方向':'column',
    '间距':f'10{像素}',
    '内边距':f'12{像素} 14{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':f'12{像素}',
    '背景':变量('dsw-alias-bg-layer-1'),
})} }}

{前缀}.guideIntro,{前缀}.guideHint{{ {样式({
    '外边距':0,
    '字号':f'12{像素}',
    '行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

/* The security warning that closes the guide: plugins run with the person's own permissions. */
{前缀}.guideSafety{{ {样式({
    '显示':'flex',
    '交叉轴对齐':'flex-start',
    '间距':f'6{像素}',
    '外边距':0,
    '内边距':f'8{像素} 10{像素}',
    '边框圆角':f'8{像素}',
    '背景':'color-mix(in srgb, var(--dsw-alias-state-warn-primary) 12%, transparent)',
    '字号':f'12{像素}',
    '行高':f'18{像素}',
    '颜色':'var(--dsw-alias-state-warn-primary)',
})} }}

{前缀}.guideSafety > svg{{ {样式({
    '弹性':'none',
    '上外边距':f'2{像素}',
})} }}

{前缀}.guideNote{{ {样式({
    '外边距':0,
    '内边距':f'8{像素} 10{像素}',
    '边框圆角':f'8{像素}',
    '背景':变量('dsw-alias-bg-layer-3'),
    '字号':f'12{像素}',
    '行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.guideList{{ {样式({
    '显示':'flex',
    '弹性方向':'column',
    '外边距':0,
    '内边距':0,
    '列表样式':'none',
})} }}

{前缀}.guideItem{{ {样式({
    '显示':'flex',
    '交叉轴对齐':'flex-start',
    '间距':f'10{像素}',
    '内边距':f'8{像素} 0',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
})} }}

{前缀}.guideIndex{{ {样式({
    '弹性':'none',
    '宽度':f'20{像素}',
    '高度':f'20{像素}',
    '边框圆角':f'999{像素}',
    '角形状':'round',
    '背景':变量('dsw-alias-bg-layer-3'),
    '字号':f'11{像素}',
    '行高':f'20{像素}',
    '文本对齐':'center',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.guideMain{{ {样式({
    '显示':'flex',
    '弹性':1,
    '弹性方向':'column',
    '间距':f'2{像素}',
    '最小宽度':0,
})} }}

{前缀}.guideTitle{{ {样式({
    '字号':f'12.5{像素}',
    '字重':600,
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.guideExample{{ {样式({
    '字号':f'12{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '溢出换行':'anywhere',
})} }}

{前缀}.guideExample code{{ {样式({
    '字体族':'var(--dsw-font-mono, ui-monospace, SFMono-Regular, Menlo, monospace)',
})} }}

{前缀}.guideExampleLabel{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

/* What the check refused, under the field. */
{前缀}.inputError{{ {样式({
    '外边距':f'-4{像素} 0 0',
    '字号':f'12{像素}',
    '行高':f'18{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

/* The footer's only action spans the dialog, as the primary action of a short form does. */
{前缀}.wide{{ {样式({
    '宽度':'100%',
    '主轴对齐':'center',
})} }}

/* The installing, installed, and failed screens: a head row, the centred
   state, the subject card, then the details toggle beside the screen's action. */
{前缀}.wizard{{ {样式({
    '显示':'flex',
    '弹性':'1 1 auto',
    '弹性方向':'column',
    '间距':f'16{像素}',
    '最小宽度':0,
    '最小高度':0,
    '内边距':f'16{像素} 20{像素} 20{像素}',
})} }}

/* Everything under the head: it scrolls when the runs' output makes the screen taller than the card. */
{前缀}.wizardScroll{{ {样式({
    '显示':'flex',
    '弹性':'1 1 auto',
    '弹性方向':'column',
    '间距':f'16{像素}',
    '最小高度':0,
    '垂直溢出':'auto',
})} }}

{前缀}.wizardHead{{ {样式({
    '显示':'flex',
    '交叉轴对齐':'center',
    '主轴对齐':'space-between',
    '最小高度':f'24{像素}',
})} }}

{前缀}.wizardBack{{ {样式({
    '显示':'inline-flex',
    '交叉轴对齐':'center',
    '间距':f'4{像素}',
    '内边距':0,
    '边框':0,
    '背景':'none',
    '字体':'inherit',
    '字号':f'15{像素}',
    '字重':600,
    '颜色':变量('dsw-alias-label-primary'),
    '光标':'pointer',
})} }}

{前缀}.wizardClose{{ {样式({
    '显示':'inline-flex',
    '交叉轴对齐':'center',
    '主轴对齐':'center',
    '宽度':f'24{像素}',
    '高度':f'24{像素}',
    '内边距':0,
    '边框':0,
    '边框圆角':f'6{像素}',
    '背景':'none',
    '颜色':变量('dsw-alias-label-tertiary'),
    '光标':'pointer',
})} }}

{前缀}.wizardClose:hover{{ {样式({
    '背景':变量('dsw-alias-bg-layer-3'),
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.wizardHero{{ {样式({
    '显示':'flex',
    '弹性方向':'column',
    '交叉轴对齐':'center',
    '间距':f'10{像素}',
    '内边距':f'8{像素} 0 4{像素}',
    '文本对齐':'center',
})} }}

{前缀}.wizardIcon{{ {样式({
    '显示':'inline-flex',
    '交叉轴对齐':'center',
    '主轴对齐':'center',
    '宽度':f'44{像素}',
    '高度':f'44{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.wizardIcon[data-tone='done']{{ {样式({
    '颜色':变量('dsw-alias-state-success-primary'),
})} }}

{前缀}.wizardIcon[data-tone='failed']{{ {样式({
    '颜色':'var(--dsw-alias-state-warn-primary)',
})} }}

{前缀}.wizardTitle{{ {样式({
    '外边距':0,
    '字号':f'18{像素}',
    '行高':f'26{像素}',
    '字重':600,
})} }}

{前缀}.wizardSub{{ {样式({
    '外边距':0,
    '字号':f'13{像素}',
    '行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '溢出换行':'anywhere',
})} }}

{前缀}.subject{{ {样式({
    '显示':'flex',
    '弹性方向':'column',
    '交叉轴对齐':'center',
    '间距':f'6{像素}',
    '内边距':f'16{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':f'12{像素}',
    '文本对齐':'center',
})} }}

{前缀}.subjectName{{ {样式({
    '外边距':0,
    '字号':f'15{像素}',
    '行高':f'22{像素}',
    '字重':600,
    '溢出换行':'anywhere',
})} }}

{前缀}.subjectDesc,{前缀}.subjectMeta{{ {样式({
    '外边距':0,
    '字号':f'13{像素}',
    '行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '溢出换行':'anywhere',
})} }}

{前缀}.wizardFoot{{ {样式({
    '显示':'flex',
    '交叉轴对齐':'center',
    '主轴对齐':'space-between',
    '间距':f'12{像素}',
})} }}

{前缀}.detailsToggle{{ {样式({
    '显示':'inline-flex',
    '交叉轴对齐':'center',
    '间距':f'4{像素}',
    '内边距':0,
    '边框':0,
    '背景':'none',
    '字体':'inherit',
    '字号':f'13{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '光标':'pointer',
})} }}

{前缀}.detailsChevron{{ {样式({
    '过渡':f'transform 160{毫秒} ease',
})} }}

{前缀}.detailsToggle[aria-expanded='true'] .detailsChevron{{ {样式({
    '变换':f'rotate(180{度})',
})} }}

{前缀}.detailsBody{{ {样式({
    '显示':'flex',
    '弹性方向':'column',
    '间距':f'8{像素}',
    '最小宽度':0,
})} }}

{前缀}.spinnerLarge{{ {样式({
    '宽度':f'28{像素}',
    '高度':f'28{像素}',
    '边框':f'3{像素} solid color-mix(in srgb, var(--dsw-alias-label-primary) 18%, transparent)',
    '上边框颜色':变量('dsw-alias-label-primary'),
    '边框圆角':'50%',
    '角形状':'round',
    '动画':f'plugin-manager-page-spin 900{毫秒} linear infinite',
})} }}

{前缀}.spinner{{ {样式({
    '宽度':f'14{像素}',
    '高度':f'14{像素}',
    '弹性':'none',
    '边框':f'2{像素} solid color-mix(in srgb, var(--dsw-alias-label-primary) 18%, transparent)',
    '上边框颜色':变量('dsw-alias-label-primary'),
    '边框圆角':'50%',
    '角形状':'round',
    '动画':f'plugin-manager-page-spin 900{毫秒} linear infinite',
})} }}

@keyframes plugin-manager-page-spin{{
    to{{ {样式({
    '变换':f'rotate(360{度})',
})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.spinner,{前缀}.spinnerLarge{{ {样式({
    '动画':'none',
})} }}
    {前缀}.detailsChevron{{ {样式({
    '过渡':'none',
})} }}
}}

{前缀}.result,{前缀}.resultWarn{{ {样式({
    '外边距':0,
    '内边距':f'8{像素} 12{像素}',
    '边框圆角':f'10{像素}',
    '字号':f'13{像素}',
    '行高':f'20{像素}',
    '背景':'color-mix(in srgb, var(--dsw-alias-state-success-primary) 10%, transparent)',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.resultWarn{{ {样式({
    '背景':'color-mix(in srgb, var(--dsw-alias-state-warn-primary) 12%, transparent)',
})} }}

/* The approval a blocked run asks for: the packages whose install scripts pnpm did not run, and the one action. */
{前缀}.approval{{ {样式({
    '显示':'flex',
    '弹性方向':'column',
    '间距':f'8{像素}',
    '内边距':f'12{像素} 14{像素}',
    '边框':f'0.5{像素} solid color-mix(in srgb, var(--dsw-alias-state-warn-primary) 40%, transparent)',
    '边框圆角':f'12{像素}',
    '背景':'color-mix(in srgb, var(--dsw-alias-state-warn-primary) 8%, transparent)',
})} }}

{前缀}.approvalTitle{{ {样式({
    '外边距':0,
    '字号':f'13{像素}',
    '字重':600,
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.approvalText{{ {样式({
    '外边距':0,
    '字号':f'12.5{像素}',
    '行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.approvalCaution{{ {样式({
    '外边距':0,
    '字号':f'12.5{像素}',
    '行高':f'18{像素}',
    '字重':600,
    '颜色':'var(--dsw-alias-state-warn-primary)',
})} }}

{前缀}.approvalList{{ {样式({
    '显示':'flex',
    '弹性换行':'wrap',
    '间距':f'6{像素}',
    '外边距':0,
    '内边距':0,
    '列表样式':'none',
})} }}

{前缀}.approvalList code{{ {样式({
    '显示':'inline-block',
    '内边距':f'2{像素} 8{像素}',
    '边框圆角':f'6{像素}',
    '背景':变量('dsw-alias-bg-layer-3'),
    '字体族':'var(--dsw-font-mono, ui-monospace, SFMono-Regular, Menlo, monospace)',
    '字号':f'12{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

/* The install terminal: the shared TerminalBlock at the bash card's smaller
   size, its output capped so an expanded log scrolls inside the dialog. */
{前缀}.terminal{{ {样式({
    变量('dsl-terminal-font'):变量('dsw-font-markdown-code-block-small'),
    变量('dsl-terminal-line-height'):f'18{像素}',
    变量('dsl-terminal-output-max-height'):f'240{像素}',
    '外边距':f'4{像素} 0 0',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l1)',
})} }}

{前缀}.dependents{{ {样式({
    '外边距':f'8{像素} 0 0',
    '左内边距':f'18{像素}',
    '字号':f'13{像素}',
    '行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.dangerButton{{ {样式({
    变量('dsw-alias-button-primary-fill'):变量('dsw-alias-state-error-primary'),
    变量('dsw-alias-button-primary-hover'):变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.detail{{ {样式({
    '显示':'flex',
    '弹性方向':'column',
})} }}

{前缀}.crumb{{ {样式({
    '显示':'inline-flex',
    '交叉轴对齐':'center',
    '间距':f'6{像素}',
    '边框':0,
    '内边距':0,
    '背景':'none',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字体':'inherit',
    '字号':f'12.5{像素}',
    '光标':'pointer',
})} }}

{前缀}.crumb:hover{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.crumb:focus-visible{{ {样式({
    '轮廓':f'2{像素} solid var(--dsw-alias-brand-primary)',
    '轮廓偏移':f'2{像素}',
})} }}

{前缀}.crumbIcon{{ {样式({
    '变换':f'rotate(90{度})',
})} }}

/* Head row: the pack's icon at one edge, its actions at the other; the name
   block sits under the icon (figma detail handoff). */
{前缀}.detailHead{{ {样式({
    '显示':'flex',
    '交叉轴对齐':'center',
    '主轴对齐':'space-between',
    '间距':f'12{像素}',
    '外边距':f'32{像素} 0 0',
})} }}

{前缀}.detailMain{{ {样式({
    '显示':'flex',
    '弹性方向':'column',
    '间距':f'8{像素}',
    '最小宽度':0,
    '上外边距':f'20{像素}',
})} }}

{前缀}.detailTitle{{ {样式({
    '外边距':0,
    '字号':f'20{像素}',
    '行高':f'28{像素}',
    '字重':500,
})} }}

{前缀}.versionTag{{ {样式({
    '弹性':'none',
    '数字变体':'tabular-nums',
})} }}

{前缀}.detailDesc{{ {样式({
    '外边距':0,
    '颜色':变量('dsw-alias-label-secondary'),
    '字号':f'14{像素}',
    '行高':f'22{像素}',
})} }}

/* The package name under the title: the exact spec that installs the package
   elsewhere, where a title of its own or a shortened name hides it. */
{前缀}.detailName{{ {样式({
    '外边距':0,
    '字号':f'12{像素}',
    '行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-caption'),
    '溢出换行':'anywhere',
})} }}

{前缀}.detailName code{{ {样式({
    '字体族':'var(--dsw-font-mono, ui-monospace, SFMono-Regular, Menlo, monospace)',
})} }}

/* The unknown-package note under the name block. */
{前缀}.detail > .detailDesc{{ {样式({
    '上外边距':f'12{像素}',
})} }}

{前缀}.detailSections{{ {样式({
    '显示':'flex',
    '弹性方向':'column',
    '间距':f'32{像素}',
    '上外边距':f'32{像素}',
})} }}

{前缀}.detailSection{{ {样式({
    '显示':'flex',
    '弹性方向':'column',
    '间距':f'12{像素}',
})} }}

{前缀}.sectionHead{{ {样式({
    '显示':'flex',
    '交叉轴对齐':'baseline',
    '间距':f'10{像素}',
})} }}

{前缀}.sectionTitle{{ {样式({
    '外边距':0,
    '字号':f'14{像素}',
    '行高':f'20{像素}',
    '字重':500,
})} }}

{前缀}.sectionCount{{ {样式({
    '字号':f'12{像素}',
    '行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

/* The way into a package's page. */
{前缀}.cardArrow{{ {样式({
    '弹性':'none',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

/* Rows sit on the page ground, one hairline apart, so they read on a white page too. */
{前缀}.rows{{ {样式({
    '显示':'flex',
    '弹性方向':'column',
    '外边距':0,
    '内边距':0,
    '列表样式':'none',
})} }}

{前缀}.row{{ {样式({
    '内边距':f'12{像素} 2{像素}',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l2)',
})} }}

{前缀}.row:last-child{{ {样式({
    '下边框':0,
})} }}

{前缀}.rowLine{{ {样式({
    '显示':'flex',
    '交叉轴对齐':'center',
    '间距':f'16{像素}',
    '最小宽度':0,
})} }}

{前缀}.rowIcon{{ {样式({
    '显示':'inline-flex',
    '弹性':'none',
    '交叉轴对齐':'center',
    '主轴对齐':'center',
    '宽度':f'40{像素}',
    '高度':f'40{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':f'10{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.rowMain{{ {样式({
    '显示':'flex',
    '弹性':1,
    '弹性方向':'column',
    '间距':f'2{像素}',
    '最小宽度':0,
})} }}

{前缀}.rowId{{ {样式({
    '字号':f'13.5{像素}',
    '行高':f'20{像素}',
    '字重':500,
    '颜色':变量('dsw-alias-label-primary'),
    '溢出换行':'anywhere',
})} }}

{前缀}.row[data-state='off'] .rowId{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.rowModule{{ {样式({
    '字体族':'var(--dsw-font-mono, ui-monospace, SFMono-Regular, Menlo, monospace)',
    '字号':f'11.5{像素}',
    '行高':f'16{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '溢出换行':'anywhere',
})} }}

/* A row with a configuration page: its name opens the page, the arrow says so. */
{前缀}.rowOpen{{ {样式({
    '显示':'inline-flex',
    '交叉轴对齐':'center',
    '间距':f'2{像素}',
    '内边距':0,
    '边框':0,
    '背景':'transparent',
    '颜色':'inherit',
    '字体':'inherit',
    '文本对齐':'left',
    '光标':'pointer',
})} }}

{前缀}.rowOpen:hover .rowId{{ {样式({
    '文本装饰':'underline',
    '下划线偏移':f'3{像素}',
})} }}

{前缀}.rowOpenIcon{{ {样式({
    '弹性':'none',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.rowOpen:hover .rowOpenIcon{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.rowState{{ {样式({
    '显示':'inline-flex',
    '弹性':'none',
    '交叉轴对齐':'center',
    '间距':f'6{像素}',
    '字号':f'12.5{像素}',
    '行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '空白':'nowrap',
})} }}

{前缀}.row[data-state='failed'] .rowState{{ {样式({
    '颜色':变量('dsw-alias-state-error-primary'),
})} }}

{前缀}.groupMore{{ {样式({
    '弹性':'none',
    '间距':f'4{像素}',
    '行结束内边距':0,
    '字号':f'14{像素}',
    '行高':f'22{像素}',
    '字重':400,
    '颜色':'color-mix(in srgb, var(--dsw-alias-label-secondary) 60%, var(--dsw-alias-label-tertiary))',
})} }}

{前缀}.groupMore:hover,{前缀}.groupMore:focus-visible{{ {样式({
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.moreHead{{ {样式({
    '显示':'flex',
    '交叉轴对齐':'center',
    '间距':f'8{像素}',
    '上内边距':f'28{像素}',
})} }}

{前缀}.moreBack{{ {样式({
    '宽度':f'28{像素}',
    '内边距':0,
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.packagePreview{{ {样式({
    '显示':'block',
    '自身交叉轴对齐':'flex-start',
    '最大宽度':'100%',
    '最大高度':f'320{像素}',
    '上外边距':f'24{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-lg'),
    '对象适应':'contain',
})} }}

{前缀}.wizardIcon[data-state='done']{{ {样式({
    '颜色':变量('dsw-alias-state-success-secondary'),
})} }}

{前缀}.wizardIcon[data-state='error']{{ {样式({
    '颜色':变量('dsw-alias-state-warn-label'),
})} }}

{前缀}.registry{{ {样式({
    '定位':'fixed',
    '层叠顺序':1100,
    '显示':'flex',
    '弹性方向':'column',
    '间距':f'4{像素}',
    '盒模型':'border-box',
    '宽度':f'min(440{像素}, calc(100{视口宽} - 24{像素}))',
    '外边距':0,
    '内边距':f'8{像素}',
    '边框':0,
    '背景':变量('dsw-alias-bg-layer-2'),
    '边框圆角':变量('dsw-radius-lg'),
    '盒阴影':变量('dsw-elevation-prominent'),
    '最小宽度':0,
})} }}

{前缀}.registryOption{{ {样式({
    '显示':'flex',
    '弹性方向':'column',
    '间距':f'4{像素}',
    '内边距':f'8{像素} 10{像素}',
    '边框圆角':变量('dsw-radius-md'),
    '光标':'pointer',
})} }}

label{前缀}.registryOption{{ {样式({
    '弹性方向':'row',
    '交叉轴对齐':'flex-start',
    '间距':f'10{像素}',
})} }}

{前缀}.registryTitle{{ {样式({
    '显示':'flex',
    '弹性换行':'wrap',
    '交叉轴对齐':'center',
    '间距':f'8{像素}',
    '字号':f'13{像素}',
    '行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.registryHint{{ {样式({
    '字号':f'12{像素}',
    '行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '溢出换行':'anywhere',
})} }}

{前缀}.registryCustomPick{{ {样式({
    '显示':'flex',
    '交叉轴对齐':'flex-start',
    '间距':f'10{像素}',
    '光标':'pointer',
})} }}

{前缀}.registryCustomField{{ {样式({
    '轮廓':'none',
    '高度':f'32{像素}',
    '左外边距':f'26{像素}',
    '内边距':f'0 10{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-md'),
    '背景':变量('dsw-alias-bg-layer-3'),
    '字体':'inherit',
    '字号':f'13{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.attemptBadge{{ {样式({
    '自身交叉轴对齐':'flex-start',
    '外边距':0,
    '内边距':f'0 6{像素}',
    '边框圆角':变量('dsw-radius-sm'),
    '背景':变量('dsw-alias-bg-layer-3'),
    '字号':f'11{像素}',
    '行高':f'18{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.pageTabs{{ {样式({
    '显示':'flex',
    '上外边距':f'-16{像素}',
})} }}

{前缀}.pageTabList{{ {样式({
    '宽度':'fit-content',
    '最小宽度':f'240{像素}',
})} }}

{前缀}.installedPanel{{ {样式({
    '显示':'flex',
    '弹性方向':'column',
    '间距':f'32{像素}',
})} }}

{前缀}.tabPanel{{ {样式({
    '显示':'flex',
    '弹性方向':'column',
    '间距':f'24{像素}',
})} }}

{前缀}.toolbar[hidden]{{ {样式({
    '显示':'none',
})} }}

{前缀}.rowFailure{{ {样式({
    '外边距':f'4{像素} 0 0 56{像素}',
    '字号':f'12{像素}',
    '行高':f'18{像素}',
    '颜色':变量('dsw-alias-state-error-primary'),
    '溢出换行':'anywhere',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'插件装载页样式',
}]
