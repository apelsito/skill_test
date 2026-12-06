from hashlib import sha256

import json
from pathlib import Path
import resource
import sys
from time import perf_counter_ns, process_time_ns


def _cgroup_root():
    try:
        path = next(line.split(':', 2)[2].lstrip('/') for line in Path('/proc/self/cgroup').read_text().splitlines()
                    if line.startswith('0::'))
        root = Path('/sys/fs/cgroup')
        leaf = root / path
        return leaf if (leaf / 'cpu.stat').is_file() else root
    except (OSError, StopIteration):
        return None


def cpu_snapshot():
    group = _cgroup_root()
    if group is None:
        return {}
    try:
        return {key: int(value) for key, value in
                (line.split() for line in (group / 'cpu.stat').read_text().splitlines())}
    except (OSError, ValueError):
        return {}


def report(workload, clocks, cpu_before, bytes_on_disk, artifact, **details):
    wall_started, cpu_started = clocks
    data = artifact.read_bytes()
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    values = {
        'workload': workload,
        'scriptWallSeconds': (perf_counter_ns() - wall_started) / 1_000_000_000,
        'scriptCpuSeconds': (process_time_ns() - cpu_started) / 1_000_000_000,
        'processPeakRSSBytes': peak if sys.platform == 'darwin' else peak * 1024,
        'workspaceBytes': bytes_on_disk,
        'artifactBytes': len(data),
        'artifactSHA256': sha256(data).hexdigest(),
        **details,
    }
    group = _cgroup_root()
    if group is not None:
        cpu_after = cpu_snapshot()
        for field, key in [('guestCpuUsageUsec', 'usage_usec'), ('guestThrottledUsec', 'throttled_usec'),
                           ('guestThrottledPeriods', 'nr_throttled')]:
            if key in cpu_after and key in cpu_before:
                values[field] = cpu_after[key] - cpu_before[key]
        for field, file in [('guestMemoryPeakBytes', 'memory.peak'), ('guestMemoryLimitBytes', 'memory.max')]:
            try:
                values[field] = int((group / file).read_text().strip())
            except (OSError, ValueError):
                pass
        try:
            for line in (group / 'memory.events').read_text().splitlines():
                key, count = line.split()
                if key in {'max', 'oom', 'oom_kill'}:
                    values['guestMemoryEvent_' + key] = int(count)
        except (OSError, ValueError):
            pass
    print('WORLD075_METRICS ' + json.dumps(values, sort_keys=True, separators=(',', ':')), flush=True)


from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
CONTENT_TYPES = 'http://schemas.openxmlformats.org/package/2006/content-types'
PKG_REL = 'http://schemas.openxmlformats.org/package/2006/relationships'
OFFICE_REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
TYPES = 'application/vnd.openxmlformats-officedocument.'
SPREADSHEET = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
WORD = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
SLIDES = 'http://schemas.openxmlformats.org/presentationml/2006/main'
DRAWING = 'http://schemas.openxmlformats.org/drawingml/2006/main'
CHART = 'http://schemas.openxmlformats.org/drawingml/2006/chart'


def content_types(overrides):
    rows = ''.join(f'<Override PartName="/{name}" ContentType="{kind}"/>' for name, kind in overrides.items())
    return (f'<Types xmlns="{CONTENT_TYPES}"><Default Extension="rels" ContentType='
            '"application/vnd.openxmlformats-package.relationships+xml"/>'
            f'<Default Extension="xml" ContentType="application/xml"/>{rows}</Types>')


def relationships(rows):
    values = ''.join(f'<Relationship Id="rId{index}" Type="{OFFICE_REL}{kind}" Target="{target}"/>'
                     for index, (kind, target) in enumerate(rows, start=1))
    return f'<Relationships xmlns="{PKG_REL}">{values}</Relationships>'


def write_package(path, entries):
    with ZipFile(path, 'w') as archive:
        for name, xml in entries.items():
            info = ZipInfo(name, (2026, 12, 6, 0, 0, 0))
            info.external_attr = 0o600 << 16
            archive.writestr(info, (XML + xml).encode(), compress_type=ZIP_DEFLATED, compresslevel=6)


CATEGORIES = ('North', 'South', 'West', 'East')
VALUES = (120, 155, 175, 142)
REL = OFFICE_REL[:-1]
GROUP_TRANSFORM = ('<a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/>'
                   '<a:chExt cx="0" cy="0"/></a:xfrm>')


def shape_tree(body=''):
    return ('<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            f'<p:grpSpPr>{GROUP_TRANSFORM}</p:grpSpPr>{body}</p:spTree>')


def slide_title(text):
    return ('<p:sp><p:nvSpPr><p:cNvPr id="2" name="Title"/><p:cNvSpPr txBox="1"/><p:nvPr/>'
            '</p:nvSpPr><p:spPr><a:xfrm><a:off x="650000" y="300000"/><a:ext cx="9800000" cy="750000"/>'
            '</a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr><p:txBody><a:bodyPr/>'
            '<a:lstStyle/><a:p><a:r><a:rPr lang="en-US" sz="3000" b="1"/>'
            f'<a:t>{escape(text)}</a:t></a:r></a:p></p:txBody></p:sp>')


def chart_frame():
    return ('<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="3" name="Regional volume"/>'
            '<p:cNvGraphicFramePr/><p:nvPr/></p:nvGraphicFramePr>'
            '<p:xfrm><a:off x="760000" y="1350000"/><a:ext cx="9760000" cy="4820000"/></p:xfrm>'
            f'<a:graphic><a:graphicData uri="{CHART}"><c:chart xmlns:c="{CHART}" r:id="rId2"/>'
            '</a:graphicData></a:graphic></p:graphicFrame>')


def chart_xml():
    def points(values):
        return ''.join(f'<c:pt idx="{index}"><c:v>{value}</c:v></c:pt>' for index, value in enumerate(values))

    category_axis = ('<c:catAx><c:axId val="101"/><c:scaling><c:orientation val="minMax"/></c:scaling>'
                     '<c:axPos val="b"/><c:tickLblPos val="nextTo"/><c:crossAx val="102"/>'
                     '<c:crosses val="autoZero"/><c:auto val="1"/><c:lblAlgn val="ctr"/><c:lblOffset val="100"/></c:catAx>')
    value_axis = ('<c:valAx><c:axId val="102"/><c:scaling><c:orientation val="minMax"/><c:min val="0"/>'
                  '</c:scaling><c:axPos val="l"/><c:majorGridlines/><c:tickLblPos val="nextTo"/>'
                  '<c:crossAx val="101"/><c:crosses val="autoZero"/><c:crossBetween val="between"/></c:valAx>')
    return (f'<c:chartSpace xmlns:c="{CHART}" xmlns:a="{DRAWING}"><c:chart><c:plotArea><c:layout/>'
            '<c:barChart><c:barDir val="col"/><c:grouping val="clustered"/><c:varyColors val="0"/>'
            '<c:ser><c:idx val="0"/><c:order val="0"/><c:tx><c:v>Transactions</c:v></c:tx>'
            '<c:spPr><a:solidFill><a:srgbClr val="176A72"/></a:solidFill></c:spPr>'
            f'<c:cat><c:strLit><c:ptCount val="{len(CATEGORIES)}"/>{points(CATEGORIES)}</c:strLit></c:cat>'
            f'<c:val><c:numLit><c:formatCode>0</c:formatCode><c:ptCount val="{len(VALUES)}"/>'
            f'{points(VALUES)}</c:numLit></c:val></c:ser><c:gapWidth val="140"/><c:axId val="101"/>'
            f'<c:axId val="102"/></c:barChart>{category_axis}{value_axis}'
            '</c:plotArea><c:plotVisOnly val="1"/></c:chart></c:chartSpace>')


def theme_xml():
    named = dict(dk1='16232B', lt1='FFFFFF', dk2='273845', lt2='F1F5F5', accent1='176A72',
                 accent2='CC6637', accent3='1C4061', accent4='AB9500', accent5='774C94',
                 accent6='68802E', hlink='1765A6', folHlink='774C94')
    colors = ''.join(f'<a:{key}><a:srgbClr val="{value}"/></a:{key}>' for key, value in named.items())
    fonts = ''.join(f'<a:{size}Font><a:latin typeface="Arial"/><a:ea typeface=""/><a:cs typeface=""/></a:{size}Font>'
                    for size in ('major', 'minor'))
    fill = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    line = f'<a:ln w="9525">{fill}<a:prstDash val="solid"/></a:ln>'
    formats = (f'<a:fillStyleLst>{fill * 3}</a:fillStyleLst><a:lnStyleLst>'
               f'{line * 3}</a:lnStyleLst>'
               f'<a:effectStyleLst>{"<a:effectStyle><a:effectLst/></a:effectStyle>" * 3}</a:effectStyleLst>'
               f'<a:bgFillStyleLst>{fill * 3}</a:bgFillStyleLst>')
    return (f'<a:theme xmlns:a="{DRAWING}" name="World075"><a:themeElements>'
            f'<a:clrScheme name="World075">{colors}</a:clrScheme><a:fontScheme name="Arial">{fonts}</a:fontScheme>'
            f'<a:fmtScheme name="World075">{formats}</a:fmtScheme></a:themeElements></a:theme>')


def main():
    prior = cpu_snapshot()
    clocks = (perf_counter_ns(), process_time_ns())
    namespaces = f'xmlns:a="{DRAWING}" xmlns:r="{REL}" xmlns:p="{SLIDES}"'
    parts = {
        'ppt/presentation.xml': 'presentationml.presentation.main',
        'ppt/slides/slide1.xml': 'presentationml.slide',
        'ppt/slideLayouts/slideLayout1.xml': 'presentationml.slideLayout',
        'ppt/slideMasters/slideMaster1.xml': 'presentationml.slideMaster',
        'ppt/theme/theme1.xml': 'theme',
        'ppt/charts/chart1.xml': 'drawingml.chart',
    }
    colors = ('bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" '
              'accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"')
    entries = {
        '[Content_Types].xml': content_types({key: TYPES + value + '+xml' for key, value in parts.items()}),
        '_rels/.rels': relationships([('officeDocument', 'ppt/presentation.xml')]),
        'ppt/presentation.xml': (f'<p:presentation {namespaces}><p:sldMasterIdLst>'
                                 '<p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
                                 '<p:sldIdLst><p:sldId id="256" r:id="rId2"/></p:sldIdLst>'
                                 '<p:sldSz cx="12192000" cy="6858000" type="screen16x9"/>'
                                 '<p:notesSz cx="6858000" cy="9144000"/></p:presentation>'),
        'ppt/_rels/presentation.xml.rels': relationships([('slideMaster', 'slideMasters/slideMaster1.xml'),
                                                          ('slide', 'slides/slide1.xml')]),
        'ppt/slides/slide1.xml': (f'<p:sld {namespaces}><p:cSld>{shape_tree(slide_title("Synthetic regional transactions") + chart_frame())}'
                                 '</p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>'),
        'ppt/slides/_rels/slide1.xml.rels': relationships([('slideLayout', '../slideLayouts/slideLayout1.xml'),
                                                         ('chart', '../charts/chart1.xml')]),
        'ppt/slideLayouts/slideLayout1.xml': (f'<p:sldLayout {namespaces} type="blank"><p:cSld name="Blank">{shape_tree()}'
                                             '</p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>'),
        'ppt/slideLayouts/_rels/slideLayout1.xml.rels': relationships([('slideMaster', '../slideMasters/slideMaster1.xml')]),
        'ppt/slideMasters/slideMaster1.xml': (f'<p:sldMaster {namespaces}><p:cSld>{shape_tree()}</p:cSld>'
                                             f'<p:clrMap {colors}/><p:sldLayoutIdLst>'
                                             '<p:sldLayoutId id="2147483649" r:id="rId1"/>'
                                             '</p:sldLayoutIdLst><p:txStyles/></p:sldMaster>'),
        'ppt/slideMasters/_rels/slideMaster1.xml.rels': relationships([('slideLayout', '../slideLayouts/slideLayout1.xml'),
                                                                      ('theme', '../theme/theme1.xml')]),
        'ppt/theme/theme1.xml': theme_xml(),
        'ppt/charts/chart1.xml': chart_xml(),
    }
    output = Path('world075-chart.pptx')
    write_package(output, entries)
    report('pptx', clocks, prior, output.stat().st_size, output, chartValues=len(VALUES), controlTotal=sum(VALUES))


if __name__ == '__main__':
    main()
