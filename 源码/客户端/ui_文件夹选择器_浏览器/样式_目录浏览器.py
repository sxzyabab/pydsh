'组件的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,动态视口高

__all__=['样式模块','所有样式']

样式模块='directory-browser'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
/* 整页遮罩层。主卡与新建框都挂在这棵根上，关着时整棵根不占位置也不挡点击 */
{前缀}.root{{ {样式({
    '定位':'fixed',
    '内嵌':0,
    '层叠顺序':1000,
    '显示':'flex',
    '交叉轴对齐':'center',
    '主轴对齐':'center',
    '内边距':f'24{像素}',
})} }}

{前缀}.root[hidden]{{ {样式({'显示':'none'})} }}

/* 遮罩自己铺满所在的那一层：主层铺整页，新建层只铺新建根 */
{前缀}.mask{{ {样式({
    '定位':'absolute',
    '内嵌':0,
    '背景':变量('dsw-alias-bg-mask-1'),
    '背景滤镜':变量('dsw-mask-blur'),
})} }}

/* 卡片基础：定位、边框、圆角与阴影。尺寸与内边距在下面的双类规则里改 */
{前缀}.dialog{{ {样式({
    '定位':'relative',
    '层叠顺序':1,
    '盒模型':'border-box',
    '显示':'flex',
    '弹性方向':'column',
    '间距':0,
    '溢出':'hidden',
    '边框':f'1{像素} solid var(--dsw-alias-border-inverted)',
    '边框圆角':f'24{像素}',
    '背景':变量('dsw-alias-bg-layer-2'),
    '盒阴影':变量('dsw-shadow-lv3'),
})} }}

/* 新建框盖在主卡之上，自己带一层只铺满它的遮罩 */
{前缀}.createRoot{{ {样式({
    '定位':'absolute',
    '内嵌':0,
    '层叠顺序':2,
    '显示':'flex',
    '交叉轴对齐':'center',
    '主轴对齐':'center',
    '内边距':f'24{像素}',
})} }}

/* Doubled class beats the base .dialog rule above regardless of order. */
/* Short viewports clamp the card: header/footer are flex-none and the
 * columns scroll, so shrinking the height keeps Open/Cancel reachable
 * instead of clipping them below a fixed overlay. */
/* The Modal card is an l2 surface and the columns below scroll on it:
   * rebind the scrollbar indirection to the elevation pair here, on the
   * surface, so it inherits down to whichever descendant scrolls (the
   * rebinding contract in ui-theme styles/scrollbar.css). */
{前缀}.dialog.dialog{{ {样式({
    '宽度':f'min(680{像素}, 100%)',
    '高度':f'min(500{像素}, calc(100{动态视口高} - 32{像素}))',
    '内边距':0,
    '间距':0,
    变量('dsh-scrollbar-thumb'):变量('dsw-alias-scrollbar-bg-l2'),
    变量('dsh-scrollbar-thumb-hover'):变量('dsw-alias-scrollbar-hover-l2'),
})} }}

/* Header block: pl24 pr14 pt16 pb8, 8px between title row and crumb row. */
{前缀}.header{{ {样式({
    '显示':'flex',
    '弹性方向':'column',
    '间距':f'8{像素}',
    '弹性':'none',
    '内边距':f'16{像素} 14{像素} 8{像素} 24{像素}',
    '下边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
})} }}

{前缀}.title{{ {样式({
    '显示':'flex',
    '交叉轴对齐':'flex-end',
    '最小高度':f'28{像素}',
    '外边距':0,
    '字号':f'16{像素}',
    '行高':f'24{像素}',
    '字重':510,
    '颜色':变量('dsw-alias-label-primary'),
})} }}

/* The bar IS the editor's box in both modes: it carries the rounded outline
 * and the inner padding, the crumbs and the input sit inside it, and hovering
 * the edit zone lights the whole row rather than the remainder right of the
 * crumbs. The negative left margin pays back the border and padding, so the
 * crumb (and input) text keeps the column the title sits in. */
{前缀}.crumbBar{{ {样式({
    '显示':'flex',
    '交叉轴对齐':'center',
    '间距':f'4{像素}',
    '盒模型':'border-box',
    '最小高度':f'24{像素}',
    '左外边距':f'-9{像素}',
    '内边距':f'0 8{像素}',
    '边框':f'1{像素} solid transparent',
    '边框圆角':变量('dsw-radius-sm'),
})} }}

/* Lit by the affordance the row belongs to, never by a crumb: a crumb's hover
 * offers navigation, not path entry. Editing keeps the outline standing. */
{前缀}.crumbBar:has({前缀}.crumbEditZone:enabled:hover),{前缀}.crumbBar:has({前缀}.crumbEditZone:focus-visible),{前缀}.crumbBar:has({前缀}.pathInput){{ {样式({
    '边框颜色':变量('dsw-alias-border-l2'),
})} }}

/* Deep chains scroll inside the trail (the effect pins the tail into view)
 * so the edit zone to the right never leaves the bar. */
/* The Miller columns keep their own row so a status/error line below never
 * competes with the fixed column widths for horizontal space. */
/* A narrow viewport shrinks the dialog below two fixed panes; the row
 * scrolls horizontally (the effect pins the child pane into view) so
 * descent never hides behind the Modal's clipping. */
/* 12px of row gap on each side of the divider; the left side reads wider
   * by the column's trailing 8px scrollbar clearance, which is deliberate —
   * the thumb needs that room, the right pane's rows do not. */
{前缀}.millerRow{{ {样式({
    '显示':'flex',
    '交叉轴对齐':'stretch',
    '弹性':'1 1 0',
    '最小高度':0,
    '间距':f'12{像素}',
    '水平溢出':'auto',
    '滚动条宽度':'none',
})} }}

{前缀}.crumbTrail{{ {样式({
    '显示':'flex',
    '交叉轴对齐':'center',
    '间距':f'4{像素}',
    '弹性':'0 1 auto',
    '最小宽度':0,
    '水平溢出':'auto',
    '滚动条宽度':'none',
})} }}

{前缀}.crumbSeat{{ {样式({
    '显示':'inline-flex',
    '交叉轴对齐':'center',
    '间距':f'4{像素}',
    '弹性':'none',
    '最小宽度':0,
})} }}

{前缀}.crumb{{ {样式({
    '边框':'none',
    '背景':'transparent',
    '内边距':0,
    '最大宽度':f'160{像素}',
    '溢出':'hidden',
    '文本溢出':'ellipsis',
    '空白':'nowrap',
    '字号':f'13{像素}',
    '行高':f'20{像素}',
    '字重':500,
    '颜色':变量('dsw-alias-label-tertiary'),
    '光标':'pointer',
})} }}

/* The trail scrolls, so an outer ring would be clipped; keep it inside. */
{前缀}.crumb:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'-2{像素}',
})} }}

{前缀}.crumb:hover{{ {样式({'颜色':变量('dsw-alias-label-primary')})} }}

{前缀}.crumbChevron{{ {样式({
    '弹性':'none',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

/* The empty remainder of the bar: a real click target that flips the bar into
 * path-edit mode. The pencil glyph seated at its right edge is the standing
 * affordance; the outline the gesture lights belongs to the bar, so the whole
 * row reads as the box the input will occupy. */
{前缀}.crumbEditZone{{ {样式({
    '显示':'flex',
    '交叉轴对齐':'center',
    '主轴对齐':'flex-end',
    '弹性':f'1 0 34{像素}',
    '最小宽度':f'34{像素}',
    '高度':f'22{像素}',
    '内边距':0,
    '边框':'none',
    '背景':'transparent',
    '光标':'text',
    '轮廓':'none',
})} }}

{前缀}.crumbEditGlyph{{ {样式({
    '弹性':'none',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

{前缀}.crumbEditZone:enabled:hover .crumbEditGlyph,{前缀}.crumbEditZone:focus-visible .crumbEditGlyph{{ {样式({
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.crumbEditZone:disabled{{ {样式({'光标':'default'})} }}

{前缀}.crumbEditZone:disabled .crumbEditGlyph{{ {样式({
    '颜色':变量('dsw-alias-label-caption'),
})} }}

/* Chrome-free: the bar around it draws the box (border, radius, padding). */
{前缀}.pathInput{{ {样式({
    '盒模型':'border-box',
    '弹性':'1 1 0',
    '最小宽度':0,
    '高度':f'22{像素}',
    '内边距':0,
    '边框':'none',
    '轮廓':'none',
    '背景':'transparent',
    '字号':f'13{像素}',
    '行高':f'20{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

/* Miller content: symmetric 16px vertical padding so the divider clears the
 * header and footer rules evenly; each column scrolls alone (column widths
 * live at .column). */
/* Anchors the floating loading pill (.loadingFloat). */
/* Right inset is slimmer than the left: the trailing column's own 8px
   * scrollbar clearance makes up the optical difference. */
{前缀}.content{{ {样式({
    '显示':'flex',
    '弹性方向':'column',
    '弹性':'1 1 0',
    '最小高度':0,
    '定位':'relative',
    '内边距':f'16{像素} 16{像素} 16{像素} 24{像素}',
})} }}

/* Columns split the row evenly around the divider (a solo column takes the
 * whole row); 256px is the floor below which the row scrolls (scrollbar
 * hidden, the effect pins the child pane into view) instead of squeezing
 * the panes. */
/* The themed scrollbar occupies the column's edge (styled scrollbars are
   * classic, gutter-taking ones); the extra clearance keeps the row pills
   * clear of the thumb. */
{前缀}.column{{ {样式({
    '显示':'flex',
    '弹性方向':'column',
    '间距':f'2{像素}',
    '弹性':'1 1 0',
    '最小宽度':f'256{像素}',
    '垂直溢出':'auto',
    '右内边距':f'8{像素}',
})} }}

{前缀}.divider{{ {样式({
    '弹性':'none',
    '宽度':f'0.5{像素}',
    '背景':变量('dsw-alias-border-l3'),
})} }}

{前缀}.rowSeat{{ {样式({
    '显示':'flex',
    '弹性':'none',
})} }}

{前缀}.row{{ {样式({
    '宽度':'100%',
    '显示':'flex',
    '交叉轴对齐':'center',
    '间距':f'4{像素}',
    '高度':f'28{像素}',
    '弹性':'none',
    '内边距':f'4{像素}',
    '边框':'none',
    '边框圆角':变量('dsw-radius-sm'),
    '背景':'transparent',
    '文本对齐':'left',
    '光标':'pointer',
})} }}

/* The column scrolls and its left edge carries no padding; keep the ring inside. */
{前缀}.row:focus-visible{{ {样式({
    '轮廓':'var(--dsw-focus-ring-width) solid var(--dsw-focus-ring-color, var(--dsw-alias-state-business-primary))',
    '轮廓偏移':f'-2{像素}',
})} }}

{前缀}.row:hover{{ {样式({'背景':变量('dsw-alias-interactive-bg-hover')})} }}

/* Selection: pill fill + the open-folder glyph in the info accent. */
{前缀}.rowSelected,{前缀}.rowSelected:hover{{ {样式({
    '背景':'var(--dsw-alias-interactive-bg-active, var(--dsw-alias-interactive-bg-hover))',
})} }}

{前缀}.rowIcon{{ {样式({
    '弹性':'none',
    '颜色':变量('dsw-alias-label-secondary'),
})} }}

{前缀}.rowIconSelected{{ {样式({
    '弹性':'none',
    '颜色':变量('dsw-alias-button-info-fill'),
})} }}

{前缀}.rowName{{ {样式({
    '弹性':'1 1 0',
    '最小宽度':0,
    '溢出':'hidden',
    '文本溢出':'ellipsis',
    '空白':'nowrap',
    '字号':f'13{像素}',
    '行高':f'20{像素}',
    '字重':500,
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.rowChevron{{ {样式({
    '弹性':'none',
    '颜色':变量('dsw-alias-label-tertiary'),
})} }}

/* The loading pill occupies the opposite corner while a stale status stays
   * visible. Reserve its widest localized footprint so wrapped text cannot
   * run underneath it on a narrow card. */
{前缀}.status,{前缀}.error{{ {样式({
    '内边距':f'4{像素}',
    '右内边距':f'120{像素}',
    '字号':f'12{像素}',
    '行高':f'18{像素}',
})} }}

{前缀}.status{{ {样式({'颜色':变量('dsw-alias-label-secondary')})} }}

{前缀}.error{{ {样式({'颜色':变量('dsw-alias-state-error-primary')})} }}

/* The slow-scan indicator floats over the content's bottom-RIGHT corner on
 * the card background instead of occupying a row: a scan must never shift
 * the columns' height, and the stale view keeps rendering beneath it (it
 * only appears at all once a scan outlives SLOW_SCAN_DELAY_MS). Right,
 * not left: the truncated/error status rows flow at the bottom LEFT and
 * stay on screen through a scan, with their reserved right padding keeping
 * both legible even on a narrow card. After .status in the cascade — the
 * element carries both classes and this padding must win the
 * same-specificity race. */
{前缀}.loadingFloat{{ {样式({
    '定位':'absolute',
    '右':f'16{像素}',
    '下':f'8{像素}',
    '内边距':f'2{像素} 8{像素}',
    '背景':变量('dsw-alias-bg-layer-2'),
})} }}

/* Footer: l3 separator on top, symmetric padding so the row sits vertically
 * centered in the bar; New-folder and the show-hidden toggle pin left. */
/* Narrow viewports wrap the confirm/cancel pair onto their own row
   * instead of clipping Open past the card's hidden overflow. */
{前缀}.footerBar{{ {样式({
    '显示':'flex',
    '交叉轴对齐':'center',
    '弹性换行':'wrap',
    '间距':f'8{像素}',
    '弹性':'none',
    '内边距':f'16{像素} 24{像素}',
    '上边框':f'0.5{像素} solid var(--dsw-alias-border-l3)',
})} }}

/* Show-hidden toggle: a subtle fixed-label text button left of the gap;
 * the pressed state seats a check glyph after the label (Menu's selected
 * vocabulary; trailing so the label never shifts) instead of flipping the
 * wording. */
{前缀}.showHiddenToggle{{ {样式({
    '显示':'inline-flex',
    '交叉轴对齐':'center',
    '间距':f'4{像素}',
    '边框':'none',
    '背景':'transparent',
    '内边距':0,
    '字号':f'13{像素}',
    '行高':f'20{像素}',
    '字重':500,
    '颜色':变量('dsw-alias-label-secondary'),
    '光标':'pointer',
    '空白':'nowrap',
})} }}

{前缀}.showHiddenToggle:hover{{ {样式({'颜色':变量('dsw-alias-label-primary')})} }}

{前缀}.showHiddenToggle:disabled{{ {样式({
    '颜色':变量('dsw-alias-label-caption'),
    '光标':'default',
})} }}

{前缀}.showHiddenToggleActive{{ {样式({'颜色':变量('dsw-alias-label-primary')})} }}

{前缀}.footerGap{{ {样式({'弹性':'1 1 0'})} }}

{前缀}.footerAction{{ {样式({'最小宽度':f'72{像素}'})} }}

/* Nested create dialog (figma 813:23278): a small centered card. */
{前缀}.createDialog.createDialog{{ {样式({
    '宽度':f'min(380{像素}, 100%)',
    '内边距':0,
    '间距':0,
})} }}

{前缀}.createBody{{ {样式({
    '显示':'flex',
    '弹性方向':'column',
    '间距':f'12{像素}',
    '内边距':f'22{像素} 24{像素} 20{像素}',
})} }}

{前缀}.createTitle{{ {样式({
    '外边距':0,
    '字号':f'16{像素}',
    '行高':f'24{像素}',
    '字重':510,
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.createIn{{ {样式({
    '外边距':0,
    '字号':f'14{像素}',
    '行高':f'22{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.createInput{{ {样式({
    '盒模型':'border-box',
    '宽度':'100%',
    '高度':f'44{像素}',
    '内边距':f'7{像素} 14{像素}',
    '边框':f'0.5{像素} solid var(--dsw-alias-border-l4)',
    '边框圆角':变量('dsw-radius-lg'),
    '轮廓':'none',
    '背景':'transparent',
    '字号':f'14{像素}',
    '行高':f'22{像素}',
    '颜色':变量('dsw-alias-label-primary'),
})} }}

{前缀}.createInput::placeholder{{ {样式({'颜色':变量('dsw-alias-label-caption')})} }}

{前缀}.createActions{{ {样式({
    '显示':'flex',
    '交叉轴对齐':'center',
    '主轴对齐':'flex-end',
    '间距':f'8{像素}',
    '上外边距':f'8{像素}',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'目录浏览器样式',
}]
