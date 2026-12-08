
var ITEM_TRACK_MODAL_MAP = {
  Matawini: '#itmTkBranch',
  itemTrackSearch: '#itmTkSearch',
  selectedBidhaa: '#itmTkBidhaa',
  trackFrom: '#itmTkFrom',
  trackTo: '#itmTkTo',
  itemTrackEmpty: '#itmTkEmpty',
  itemTrackResult: '#itmTkResult',
  PrintItemTrack: '#itmTkPrint',
  itemTrackTitle: '#itmTkTitle',
  itemTrackPeriod: '#itmTkPeriod',
  itemTrackSummary: '#itmTkSummary',
  itemTrackBody: '#itmTkBody',
  itemTrackDuka: '#itmTkDuka',
  itemTrackUser: '#itmTkUser',
  itemTrackImg: '#itmTkImg',
  itemTrackImgWrap: '#itmTkImgWrap'
}

var ITEM_TRACK_CTX = null

function setItemTrackCtx(ctx) {
  ITEM_TRACK_CTX = ctx || null
}

function withItemTrackCtx(ctx, fn) {
  // Keep ctx for async work started inside fn (e.g. loadItemTrack AJAX).
  // Caller should clear with setItemTrackCtx(null) when leaving that view.
  var prev = ITEM_TRACK_CTX
  ITEM_TRACK_CTX = ctx || null
  try {
    return fn()
  } catch (err) {
    ITEM_TRACK_CTX = prev
    throw err
  }
}

function itemTrackModalOpen() {
  var $m = $('#itemTrackModal')
  return $m.length && ($m.hasClass('show') || $m.data('bs.modal') && $m.data('bs.modal')._isShown)
}

function itSel(id) {
  if (ITEM_TRACK_CTX && ITEM_TRACK_CTX[id]) {
    var $forced = $(ITEM_TRACK_CTX[id])
    if ($forced.length) return $forced
  }
  var modalSel = ITEM_TRACK_MODAL_MAP[id]
  if (modalSel && itemTrackModalOpen() && $(modalSel).length) return $(modalSel)
  if (modalSel && !$('#' + id).length && $(modalSel).length) return $(modalSel)
  return $('#' + id)
}

function bindItemTrackSearch($input) {
  if (!$input || !$input.length || $input.data('itmTkBound')) return
  $input.data('itmTkBound', 1)
  $input.autocomplete({
    minLength: 1,
    appendTo: $input.closest('#itemTrackModal').length ? '#itemTrackModal .modal-content' : 'body',
    source: function (request, response) {
      $.ajax({
        type: 'POST',
        url: '/riport/ItemTrackSearch',
        data: {
          q: request.term,
          d: itSel('Matawini').val(),
          csrfmiddlewaretoken: $('input[name=csrfmiddlewaretoken]').val()
        }
      }).then(function (data) {
        var items = (data && data.items) ? data.items : []
        response(items.map(function (it) {
          return {
            label: it.label,
            value: it.label,
            id: it.id,
            unit: it.unit || '',
            name: it.name,
            img: it.img || ''
          }
        }))
      }).catch(function () {
        response([])
      })
    },
    select: function (e, ui) {
      itSel('selectedBidhaa').val(ui.item.id)
      $input.val(ui.item.label)
      setItemTrackImg(ui.item.img || '')
      loadItemTrack()
      return false
    }
  })
  if ($input.data('ui-autocomplete')) {
    $input.autocomplete('instance')._renderItem = function (ul, item) {
      var imgHtml = item.img
        ? '<img src="' + String(item.img).replace(/"/g, '') + '" alt="" class="itm-tk-ac-thumb">'
        : '<span class="itm-tk-ac-ph"></span>'
      return $('<li>').append(
        $('<div class="d-flex align-items-center">').append(imgHtml).append(
          $('<span class="ml-2">').text(item.label)
        )
      ).appendTo(ul)
    }
  }
  $input.on('input', function () {
    itSel('selectedBidhaa').val('')
    setItemTrackImg('')
  })
}

function setItemTrackImg(url) {
  var $img = itSel('itemTrackImg')
  var $wrap = itSel('itemTrackImgWrap')
  if (!$img.length && !$wrap.length) return
  var src = String(url || '').trim()
  var $ph = $wrap.length ? $wrap.find('.sr-itm-tk-photo-ph, #srItmTkImgPh, #itmTkImgPh, #itemTrackImgPh') : $()
  if (src) {
    $img.attr('src', src).show()
    if ($wrap.length) {
      $wrap.show().addClass('has-img')
    }
    if ($ph.length) $ph.hide()
  } else {
    $img.attr('src', '').hide()
    if ($wrap.length) {
      // Keep a visible photo frame in stock-panel track view; hide only legacy wraps.
      if ($wrap.is('#srItmTkImgWrap') || $wrap.hasClass('sr-itm-tk-photo')) {
        $wrap.show().removeClass('has-img')
        if ($ph.length) $ph.show()
      } else {
        $wrap.hide().removeClass('has-img')
      }
    }
  }
}

function initItemTrackDefaults() {
  if (!itSel('trackFrom').val()) {
    itSel('trackFrom').val(moment().startOf('month').format('YYYY-MM-DD'))
  }
  if (!itSel('trackTo').val()) {
    itSel('trackTo').val(moment().format('YYYY-MM-DD'))
  }
  bindItemTrackSearch($('#itemTrackSearch'))
  bindItemTrackSearch($('#itmTkSearch'))
}

$(document).ready(function () {
  initItemTrackDefaults()
})

function actorLabel(ev) {
  var name = (ev.by || '').trim()
  if (ev.by_kind === 'waiter') {
    var tag = lang('Iliuzwa na waiter', 'Sold by waiter')
    return name ? (tag + ': ' + name) : tag
  }
  return name
}

function kindLabel(kind) {
  var map = {
    purchase: lang('Manunuzi', 'Purchase'),
    added: lang('Kuongezwa', 'Added'),
    production: lang('Uzalishaji', 'Production'),
    received: lang('Kupokea (uhamisho)', 'Received (transfer)'),
    sale: lang('Mauzo', 'Sale'),
    sale_return: lang('Kurudisha mauzo', 'Sales return'),
    damage: lang('Kuharibika', 'Damaged'),
    lost: lang('Kupotea', 'Lost'),
    expire: lang('Muda umepita', 'Expired'),
    used: lang('Matumizi', 'Used'),
    used_production: lang('Tumika uzalishaji', 'Used in production'),
    transfer_out: lang('Kuhamisha nje', 'Transferred out'),
    pu_return: lang('Kurudisha manunuzi', 'Purchase return'),
    adjust: lang('Marekebisho', 'Adjustment'),
    registered: lang('Usajili', 'Registered')
  }
  return map[kind] || kind
}

function qtyCell(n) {
  var v = Number(n) || 0
  if (!v) return ''
  return floatValue(v)
}

function loadItemTrack() {
  var ctx = ITEM_TRACK_CTX
  var bidhaa = Number(itSel('selectedBidhaa').val() || 0)
  if (!bidhaa) {
    toastr.warning(lang('Chagua bidhaa kwanza', 'Select an item first'), lang('Taarifa', 'Info'), { timeOut: 2500 })
    return
  }
  var from = itSel('trackFrom').val()
  var to = itSel('trackTo').val()
  if (!from || !to) {
    toastr.warning(lang('Weka tarehe ya kuanzia na hadi', 'Set from and to dates'), lang('Taarifa', 'Info'), { timeOut: 2500 })
    return
  }
  var branch = itSel('Matawini').val()
  var tf = moment(from).startOf('day').format()
  var tt = moment(to).endOf('day').format()

  $('#loadMe').modal('show')
  $.ajax({
    type: 'POST',
    url: '/riport/ItemTrackData',
    data: {
      bidhaa: bidhaa,
      d: branch,
      tf: tf,
      tt: tt,
      csrfmiddlewaretoken: $('input[name=csrfmiddlewaretoken]').val()
    }
  }).then(function (resp) {
    $('#loadMe').modal('hide')
    if (typeof hideLoading === 'function') hideLoading()
    var prev = ITEM_TRACK_CTX
    ITEM_TRACK_CTX = ctx
    try {
      if (!resp || !resp.success) {
        toastr.error(lang('Taarifa hazikupatikana', 'Could not load data'), lang('Hitilafu', 'Error'), { timeOut: 3000 })
        itSel('itemTrackEmpty').text(lang('Taarifa hazikupatikana', 'Could not load data')).show()
        return
      }
      renderItemTrack(resp, from, to)
    } finally {
      ITEM_TRACK_CTX = prev || ctx
    }
  }).catch(function () {
    $('#loadMe').modal('hide')
    if (typeof hideLoading === 'function') hideLoading()
    var prev = ITEM_TRACK_CTX
    ITEM_TRACK_CTX = ctx
    try {
      toastr.error(lang('Hitilafu ya muunganiko', 'Connection error'), lang('Hitilafu', 'Error'), { timeOut: 3000 })
      itSel('itemTrackEmpty').text(lang('Hitilafu ya muunganiko', 'Connection error')).show()
    } finally {
      ITEM_TRACK_CTX = prev || ctx
    }
  })
}

function renderItemTrack(resp, from, to) {
  var item = resp.item || {}
  var unit = item.unit ? ' (' + item.unit + ')' : ''
  itSel('itemTrackEmpty').hide()
  itSel('itemTrackResult').show()
  itSel('PrintItemTrack').show()
  setItemTrackImg(item.img || '')
  itSel('itemTrackTitle').text((item.name || '') + (item.namba ? ' — ' + item.namba : '') + (item.aina ? ' · ' + item.aina : ''))
  itSel('itemTrackPeriod').html(
    lang('Kuanzia', 'From') + ' <span class="brown">' + moment(from).format('DD/MM/YYYY') + '</span> ' +
    lang('hadi', 'to') + ' <span class="brown">' + moment(to).format('DD/MM/YYYY') + '</span>' +
    (unit ? ' · ' + lang('Kipimo', 'Unit') + ': ' + item.unit : '')
  )

  var events = resp.events || []

  itSel('itemTrackSummary').html(
    '<tr class="weight600" style="background-color: rgba(160, 57, 49, 0.13)">' +
      '<td>' + lang('Idadi kufungua', 'Opening qty') + '</td>' +
      '<td class="text-right">' + floatValue(resp.open_qty) + '</td>' +
    '</tr>' +
    '<tr>' +
      '<td>' + lang('Zilizoingia', 'In') + '</td>' +
      '<td class="text-right" style="color:green">' + floatValue(resp.qty_in) + '</td>' +
    '</tr>' +
    '<tr>' +
      '<td>' + lang('Zilizotoka', 'Out') + '</td>' +
      '<td class="text-right" style="color:brown">' + floatValue(resp.qty_out) + '</td>' +
    '</tr>' +
    '<tr class="weight600">' +
      '<td>' + lang('Idadi kufunga', 'Closing qty') + '</td>' +
      '<td class="text-right">' + floatValue(resp.close_qty) + '</td>' +
    '</tr>' +
    '<tr>' +
      '<td class="text-muted">' + lang('Miamala', 'Movements') + '</td>' +
      '<td class="text-right text-muted">' + events.length + '</td>' +
    '</tr>' +
    '<tr>' +
      '<td class="text-muted">' + lang('Idadi sasa', 'Current qty') + '</td>' +
      '<td class="text-right text-muted">' + floatValue(resp.current_qty) + '</td>' +
    '</tr>'
  )

  if (!events.length) {
    itSel('itemTrackBody').html('<tr><td colspan="8" class="text-muted">' + lang('Hakuna miamala kwenye muda huu', 'No movements in this period') + '</td></tr>')
    return
  }

  var rows =
    '<tr>' +
      '<td>' + moment(from).format('DD/MM/YYYY') + '</td>' +
      '<td class="weight600">' + lang('Kianzio', 'Opening') + '</td>' +
      '<td></td><td></td>' +
      '<td class="text-right weight600">' + floatValue(resp.open_qty) + '</td>' +
      '<td></td><td></td><td></td>' +
    '</tr>'

  events.forEach(function (ev) {
    var note = ev.note ? ' <span class="text-muted smallFont">' + ev.note + '</span>' : ''
    rows +=
      '<tr>' +
        '<td class="noWordCut">' + (ev.tarehe ? moment(ev.tarehe).format('DD/MM/YYYY HH:mm') : '') + '</td>' +
        '<td>' + kindLabel(ev.kind) + note + '</td>' +
        '<td class="text-right" style="color:green">' + qtyCell(ev.qty_in) + '</td>' +
        '<td class="text-right" style="color:brown">' + qtyCell(ev.qty_out) + '</td>' +
        '<td class="text-right">' + floatValue(ev.balance) + '</td>' +
        '<td>' + (ev.code || '') + '</td>' +
        '<td class="noWordCut">' + actorLabel(ev) + '</td>' +
        '<td>' + (ev.dukaN || '') + '</td>' +
      '</tr>'
  })

  rows +=
    '<tr class="weight600">' +
      '<td>' + moment(to).format('DD/MM/YYYY') + '</td>' +
      '<td>' + lang('Kufunga', 'Closing') + '</td>' +
      '<td></td><td></td>' +
      '<td class="text-right">' + floatValue(resp.close_qty) + '</td>' +
      '<td></td><td></td><td></td>' +
    '</tr>'

  itSel('itemTrackBody').html(rows)
}

function openItemTrackModal(e) {
  if (e) e.preventDefault()
  if (typeof closeSmallSearch === 'function') closeSmallSearch()
  $('body').removeClass('small-search-open')
  $('#smallSearchPop').hide().attr('aria-hidden', 'true')
  initItemTrackDefaults()
  $('#itemTrackModal').modal('show')
  setTimeout(function () {
    bindItemTrackSearch($('#itmTkSearch'))
    $('#itmTkSearch').trigger('focus')
  }, 250)
}

$('body').on('click', '.openItemTrackModal', openItemTrackModal)

$('body').on('click', '#PrintItemTrack, #itmTkPrint, #srItmTkPrint', function () {
  var result = itSel('itemTrackResult')[0]
  if (!result || result.style.display === 'none') {
    toastr.warning(lang('Onesha ripoti kwanza', 'Show the report first'), lang('Taarifa', 'Info'), { timeOut: 2500 })
    return
  }
  var dukaName = itSel('itemTrackDuka').val() || ''
  var printedBy = (itSel('itemTrackUser').val() || '').trim()
  var title = (itSel('itemTrackTitle').text() || '').trim()
  var period = (itSel('itemTrackPeriod').text() || '').trim()
  var printDate = moment().format('ddd, DD MMM YYYY HH:mm')
  var clone = result.cloneNode(true)
  clone.querySelectorAll('button').forEach(function (el) { el.remove() })

  var html = '<!DOCTYPE html>\n<html><head><meta charset="UTF-8"><title>' + dukaName + ' — ' +
    lang('Mwenendo wa Bidhaa', 'Item Movement Track') + '</title><style>' +
    'body{font-family:Arial,sans-serif;font-size:12px;color:#222;padding:16px}' +
    'h2,h4{margin:0 0 4px;text-align:center} table{width:100%;border-collapse:collapse;margin-top:10px}' +
    'th,td{border:1px solid #ccc;padding:4px 7px} thead th{background:#f0f0f0}' +
    '.text-right{text-align:right} .print-meta{text-align:center;color:#555;margin-bottom:12px}' +
    '</style></head><body>' +
    '<h2>' + dukaName + '</h2>' +
    '<h4>' + lang('Mwenendo wa Bidhaa', 'Item Movement Track') + '</h4>' +
    '<div class="print-meta"><strong>' + title + '</strong><br>' + period +
    (printedBy ? '<br>' + lang('Aliyechapisha', 'Printed by') + ': ' + printedBy : '') +
    ' · ' + printDate + '</div>' +
    clone.innerHTML +
    '<script>window.onload=function(){window.print();}<\/script></body></html>'

  var win = window.open('', '_blank')
  if (win) {
    win.document.write(html)
    win.document.close()
  } else {
    toastr.warning(lang('Ruhusu popup ili kuprint', 'Allow popups to print'), lang('Taarifa', 'Info'), { timeOut: 3000 })
  }
})
