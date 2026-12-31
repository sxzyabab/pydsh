'向导体的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素

__all__=['样式模块','所有样式']

样式模块='sidebar-right-guide'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
/* The guide body's own sheet: its domain owns these rules, so the shell's
   stylesheet does not carry them. Tokens only. */

/* The capsules form one centred column at the column's own 14px gap, lifted
   above the body's middle by the spacer below. The minimum height centres a
   short guide while allowing a tall guide to grow into the pane's scroller. */
{前缀}.guide{{ {样式({
    变量('dsl-guide-entry-radius'):变量('dsw-radius-xl'),
    '显示':'flex',
    '弹性方向':'column',
    '间距':f'14{像素}',
    '交叉轴对齐':'center',
    '主轴对齐':'center',
    '盒模型':'border-box',
    '最小高度':'100%',
    '内边距':f'0 24{像素}',
})} }}

/* The lift, as a share of the pane's height (a column flex basis resolves
   against it): the centred column rises 5% of the pane, and a short pane
   gives it up before the capsules clip. */
{前缀}.guide::after{{ {样式({
    '内容':"''",
    '弹性':'0 1 10%',
})} }}

/* The guide tab's own compass above the capsules, at 56px on watermark ink —
   not a control. The ink is pinned to the pure-gray static ramp per theme
   because the label aliases all ride the bluish ramp, whose cast shows at
   this size. Its margin over the column's gap holds the first capsule 30px
   below it; the capsules keep the bare gap between them. */
{前缀}.hero{{ {样式({
    '显示':'flex',
    '下外边距':f'16{像素}',
    '颜色':变量('dsw-static-neutral-200'),
})} }}

:global(body[data-ds-dark-theme]) {前缀}.hero{{ {样式({
    '颜色':变量('dsw-static-neutral-700'),
})} }}

/* A filled pill, 380px wide by default, its icon and text anchored at the
   left inset; `max-width: 100%` shrinks it inside the column's own 24px
   insets, so a narrow pane still keeps that gutter. The 56px minimum is the
   title-only height; a capsule with a description grows on its vertical
   padding. Long text ellipsizes inside rather than widening it. */
{前缀}.entry{{ {样式({
    '显示':'flex',
    '间距':f'14{像素}',
    '交叉轴对齐':'center',
    '盒模型':'border-box',
    '宽度':f'380{像素}',
    '最大宽度':'100%',
    '最小高度':f'56{像素}',
    '内边距':f'14{像素} 20{像素}',
    '颜色':变量('dsw-alias-label-primary'),
    '字体':'inherit',
    '文本对齐':'left',
    '背景':变量('dsw-alias-bg-layer-1'),
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
    '边框圆角':变量('dsl-guide-entry-radius'),
    '光标':'pointer',
})} }}

{前缀}.entry:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

/* A fixed 26px box — the described glyph's size — so an entry's glyph sits
   centred and every capsule's words start at the same left edge while glyph
   sizes differ. */
{前缀}.entryIcon{{ {样式({
    '显示':'flex',
    '弹性':'none',
    '交叉轴对齐':'center',
    '主轴对齐':'center',
    '宽度':f'26{像素}',
    '高度':f'26{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

/* The capsule's placeholder cube on ink one step quieter than a registered
   glyph's, marking the unclaimed slot. */
{前缀}.placeholderInk{{ {样式({
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

/* The capsule's words in one column beside the glyph: the title, and the
   description while the guide shows one. */
{前缀}.entryText{{ {样式({
    '显示':'flex',
    '弹性':1,
    '弹性方向':'column',
    '间距':f'3{像素}',
    '最小宽度':0,
})} }}

{前缀}.entryTitle{{ {样式({
    '溢出':'hidden',
    '字号':f'14{像素}',
    '行高':1.4,
    '空白':'nowrap',
    '文本溢出':'ellipsis',
})} }}

/* One line under the title on the quieter ink; it ellipsizes like the title. */
{前缀}.entryDescription{{ {样式({
    '溢出':'hidden',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'11{像素}',
    '行高':1.4,
    '空白':'nowrap',
    '文本溢出':'ellipsis',
})} }}

/* The chip title's compass, beside the label the strip lays out; the glyph
   draws on currentColor, so this ink is the chip rendering's own. */
{前缀}.titleIcon{{ {样式({
    '弹性':'none',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.entryCell{{ {样式({
    '宽度':f'380{像素}',
    '最大宽度':'100%',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'向导体样式',
}]
