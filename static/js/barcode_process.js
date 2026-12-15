const  beep_audio_ = document.getElementById("beep_audio");
let SCANCELL = 0

function useHtml5CodeScanner() {
    return typeof ISMOBILE !== 'undefined' && !!ISMOBILE
}

$(function() {
    if (typeof HTMLCanvasElement !== 'undefined' && !HTMLCanvasElement.prototype._tbWillReadPatch) {
      const origGetContext = HTMLCanvasElement.prototype.getContext
      HTMLCanvasElement.prototype.getContext = function (type, attrs) {
        if (type === '2d' && this.closest && this.closest('#interactive, #livestream_scanner')) {
          attrs = Object.assign({}, attrs || {}, { willReadFrequently: true })
        }
        return origGetContext.call(this, type, attrs)
      }
      HTMLCanvasElement.prototype._tbWillReadPatch = true
    }

    // Create the QuaggaJS config object for the live stream
    var liveStreamConfig = {
            inputStream: {
                type : "LiveStream",
                constraints: {
                    width: { ideal: 1280 },
                    height: { ideal: 720 }
                }
            },
            locator: {
                patchSize: "small",
                halfSample: false
            },
            numOfWorkers: (navigator.hardwareConcurrency ? navigator.hardwareConcurrency : 4),
            decoder: {
                "readers":[
                    {"format":"ean_reader","config":{}}
                ]
            },
            locate: true
        };
    // The fallback to the file API requires a different inputStream option. 
    // The rest is the same 
    var fileConfig = $.extend(
            {}, 
            liveStreamConfig,
            {
                inputStream: {
                    size: 800
                }
            }
        );
    // Laptop cameras: Quagga. Phones: html5-qrcode (better barcode + QR).
    $('#livestream_scanner').on('shown.bs.modal', function (e) {
        if (useHtml5CodeScanner()) {
            $(this).modal('hide')
            start_can()
            return
        }

        function startQuaggaWith(config, allowRetry) {
            Quagga.init(config, function(err) {
                if (err) {
                    if (allowRetry) {
                        const loose = $.extend(true, {}, config)
                        loose.inputStream.constraints = {}
                        startQuaggaWith(loose, false)
                        return
                    }
                    $('#livestream_scanner .modal-body .error').html('<div class="alert alert-danger"><strong><i class="fa fa-exclamation-triangle"></i> '+err.name+'</strong>: '+err.message+'</div>');
                    return;
                }
                Quagga.start();
                if (window.TbScanCamera && typeof TbScanCamera.enhance === 'function') {
                  setTimeout(function () { TbScanCamera.enhance('interactive') }, 250)
                }
            });
        }
        startQuaggaWith(liveStreamConfig, true);
    });
    
    // Make sure, QuaggaJS draws frames an lines around possible 
    // barcodes on the live stream (desktop only)
    if (!useHtml5CodeScanner() && window.Quagga) Quagga.onProcessed(function(result) {

        var drawingCtx = Quagga.canvas.ctx.overlay,
            drawingCanvas = Quagga.canvas.dom.overlay;

        if (result) {
            if (result.boxes) {
                drawingCtx.clearRect(0, 0, parseInt(drawingCanvas.getAttribute("width")), parseInt(drawingCanvas.getAttribute("height")));
                result.boxes.filter(function (box) {
                    return box !== result.box;
                }).forEach(function (box) {
                    Quagga.ImageDebug.drawPath(box, {x: 0, y: 1}, drawingCtx, {color: "green", lineWidth: 2});
                });
            }

            if (result.box) {
                Quagga.ImageDebug.drawPath(result.box, {x: 0, y: 1}, drawingCtx, {color: "#00F", lineWidth: 2});
            }

            if (result.codeResult && result.codeResult.code) {
                Quagga.ImageDebug.drawPath(result.line, {x: 'x', y: 'y'}, drawingCtx, {color: 'red', lineWidth: 3});
            }
        }
    });
    
    // Once a barcode had been read successfully, stop quagga and 
    // close the modal after a second to let the user notice where 
    // the barcode had actually been found.
    if (!useHtml5CodeScanner() && window.Quagga) Quagga.onDetected(function(result) {    
        beep_play()		
        if (result.codeResult.code){
            const code = result.codeResult.code
            if (window.POSDATA && typeof posHandleBarcodeScan === 'function') {
                posHandleBarcodeScan(code)
                Quagga.stop()
                setTimeout(function(){ $('#livestream_scanner').modal('hide');$('#livestream_scanner').data('pos',0) }, 100)
                return
            }
            if ((document.getElementById('waiterPageRoot') || document.getElementById('deviceDashboardRoot')) && typeof waiterHandleBarcodeScan === 'function') {
                waiterHandleBarcodeScan(code)
                Quagga.stop()
                setTimeout(function(){ $('#livestream_scanner').modal('hide');$('#livestream_scanner').data('pos',0) }, 100)
                return
            }
            //if the itme edit modal is shown......................//   
            if(SEARCH_ITM_BY_BARCODE){
                searchBarCode(result)
            }else{
                getItemsForItems(result)
            }

            SEARCH_ITM_BY_BARCODE = 0

            Quagga.stop();	
            setTimeout(function(){ $('#livestream_scanner').modal('hide');$('#livestream_scanner').data('pos',0) }, 100);			
        }
    });
    



    // Stop quagga in any case, when the modal is closed
    $('#livestream_scanner').on('hide.bs.modal', function(){
        if (window.TbScanCamera && typeof TbScanCamera.cleanup === 'function') {
            TbScanCamera.cleanup()
        }
        if (!useHtml5CodeScanner() && window.Quagga){
            Quagga.stop();	
        }
        $('#livestream_scanner').data('pos',0)
    });
    
 


});

// $('body').on('click','.live_code_scanner',function(){
//     $('#livestream_scanner').data('pos',$(this).data('pos'))
// })


function getItemsForItems(result){
        const pos = $('#livestream_scanner').data('pos'),
              codeqb = String(result?.codeResult?.code || result || '').trim()
        if (!codeqb) return

        // About Item (edit) — fill barcode field
        if($("#Item_editModal").data('bs.modal')?._isShown){
            $('#bar_code_place').val(codeqb);
            return
        }

        // Register item from other branch — search & fill form
        if($("#fromOtherStocku").data('bs.modal')?._isShown){
            const bidh = (typeof StoreNje !== 'undefined' && StoreNje.data) ? StoreNje.data : []
            const matchi = bidh.filter(x => String(x.sirio || '').trim() === codeqb)

            if(matchi.length > 0){
                placedataI(matchi[0].id)
            } else {
                toastr.warning(
                    typeof lang === 'function'
                        ? lang('Barcode haijapatikana kwenye matawi', 'Barcode not found in other branches')
                        : 'Barcode not found',
                    '',
                    { timeOut: 2500 }
                )
                $('#fetch_item').val(codeqb)
            }
            return
        }

        // Item/Service Register — fill Bar Code field
        if($("#add-products").data('bs.modal')?._isShown || $('#code-ya-bidhaa').length){
            if(!pos){
                $('#code-ya-bidhaa').val(codeqb);
                return
            }
        }

        if(!pos){
            $('#code-ya-bidhaa').val(codeqb);
            return
        }

        // POS cart row barcode lookup (legacy)
        let bidh = Items.data,
            matchi = bidh.filter(x => String(x.sirio || '').trim() === codeqb)

        if(matchi.length > 0){
            let prdc = matchi[0].id
            placedata(pos, prdc)
            color_size(prdc, pos, coloredItem.state, ItemsSize.state)
        } else {
            $('#add-products').modal('show')
            $('#code-ya-bidhaa').val(codeqb);
        }
}


function qrNormalizeHost(h) {
  return String(h || '').toLowerCase().replace(/^www\./, '').split(':')[0]
}

function qrLooksLikeAppUrl(raw, host) {
  const text = String(raw || '').trim()
  if (!text) return false
  if (text.startsWith('/')) return true
  const appHost = qrNormalizeHost(host || window.location.host)
  const appHostNoPort = qrNormalizeHost(window.location.hostname)
  const lower = text.toLowerCase()
  if (appHost && lower.includes(appHost)) return true
  if (appHostNoPort && lower.includes(appHostNoPort)) return true
  // Brand domain even if currently on another host (staging / preview)
  if (lower.includes('fanyabiashara.com')) return true
  try {
    const href = /^https?:\/\//i.test(text) ? text : ('https://' + text.replace(/^\/+/, ''))
    const u = new URL(href)
    return qrNormalizeHost(u.hostname) === appHostNoPort ||
      qrNormalizeHost(u.hostname) === 'fanyabiashara.com'
  } catch (e) {
    return false
  }
}

/**
 * Open QR URL without stripping the domain into a broken path.
 * Same-app links stay on current origin (required for PWA).
 */
function navigateFromQrScan(rawResult) {
  const raw = String(rawResult || '').trim()
  if (!raw) return false

  if (raw.startsWith('/')) {
    window.location.assign(raw)
    return true
  }

  let parsed = null
  try {
    if (/^https?:\/\//i.test(raw)) {
      parsed = new URL(raw)
    } else if (/^[a-z0-9.-]+[:\d]*\//i.test(raw)) {
      // e.g. fanyabiashara.com/buzinessProfile?value=2
      parsed = new URL('https://' + raw.replace(/^\/+/, ''))
    }
  } catch (e) {
    parsed = null
  }

  if (!parsed) return false

  const sameApp =
    qrNormalizeHost(parsed.hostname) === qrNormalizeHost(window.location.hostname) ||
    qrNormalizeHost(parsed.hostname) === 'fanyabiashara.com'

  if (sameApp) {
    const dest = (parsed.pathname || '/') + (parsed.search || '') + (parsed.hash || '')
    // Full same-origin navigation keeps PWA scope / cookies intact
    window.location.assign(window.location.origin + dest)
    return true
  }

  window.location.assign(parsed.href)
  return true
}

function qr_success(result){
  
     const sessionOpen = window.TbBarcode && typeof TbBarcode.isSessionOpen === 'function' && TbBarcode.isSessionOpen()
     const fieldCapture = window.TbBarcode && typeof TbBarcode.isFieldCaptureOpen === 'function' && TbBarcode.isFieldCaptureOpen()
     if (!sessionOpen) {
       $("#livestream__qr_scanner").modal('hide');
     }
     const url = window.location.host,
           isbar = Number(result) || 0
     const code = String(result || '').trim()

    // Field capture for register/edit/other-branch is handled by TbBarcode.openFieldCapture.
    if (fieldCapture) {
        SEARCH_ITM_BY_BARCODE = 0
        return
    }

    // Continuous POS/waiter session
    if (sessionOpen && window.POSDATA && typeof posHandleBarcodeScan === 'function' && code) {
        posHandleBarcodeScan(code)
        SEARCH_ITM_BY_BARCODE = 0
        return
    }
    if (sessionOpen && (document.getElementById('waiterPageRoot') || document.getElementById('deviceDashboardRoot')) && typeof waiterHandleBarcodeScan === 'function' && code) {
        waiterHandleBarcodeScan(code)
        SEARCH_ITM_BY_BARCODE = 0
        return
    }

    // Register / edit / other-branch (one-shot via barcode_process scanner)
    if (
        $("#Item_editModal").data('bs.modal')?._isShown ||
        $("#fromOtherStocku").data('bs.modal')?._isShown ||
        $("#add-products").data('bs.modal')?._isShown
    ) {
        getItemsForItems(code || result)
        SEARCH_ITM_BY_BARCODE = 0
        return
    }

    if (window.POSDATA && typeof posHandleBarcodeScan === 'function' && code) {
        posHandleBarcodeScan(code)
        SEARCH_ITM_BY_BARCODE = 0
        return
    }
    if ((document.getElementById('waiterPageRoot') || document.getElementById('deviceDashboardRoot')) && typeof waiterHandleBarcodeScan === 'function' && code) {
        waiterHandleBarcodeScan(code)
        SEARCH_ITM_BY_BARCODE = 0
        return
    }
           
           
    //   console.log({result,SCANCELL})
    if(isbar!=0){
             
            if(SEARCH_ITM_BY_BARCODE){
                
                data = {
                  data:{
                    valued:result?.codeResult?.code || result,
                    code:1,
                    onshelf:SEARCH_ONSHELF,
                    shop:ON_SHOP,
                  },
                  url:'/searchAll'
                }
                LoadToDB(data)

            }else{
                getItemsForItems(isbar)
            }

            SEARCH_ITM_BY_BARCODE = 0

    }else{
       if (SCANCELL) {
         if (qrLooksLikeAppUrl(result, url)) {
           addPosCell({url, result})
         } else {
           toastr.error(lang('QR-CODE haitambuliki','Unknown QR-CODE'), 'error Alert', {timeOut: 2000})
         }
       } else if (!navigateFromQrScan(result)) {
         toastr.error(lang('QR-CODE haitambuliki','Unknown QR-CODE'), 'error Alert', {timeOut: 2000})
       }
    }
     

  }
  
  
  function error(err){
      console.error(err);
  }

  //Thie is when user scan qr to trigger his location
   function addPosCell(data){
        let cell = 0
        try {
          const raw = String(data.result || '')
          const href = raw.match(/^https?:\/\//i) ? raw : ('https://' + raw.replace(/^\/+/, ''))
          const u = new URL(href)
          cell = Number(u.searchParams.get('cell') || 0)
        } catch (e) {
          const the_url = `${data.url}/buzinessProfile?value=${SCANCELL}&cell=`
          cell = Number(String(data.result || '').replace(the_url, '')) || 0
        }

         if ($('#guest_compound_shop').length && typeof guestCompoundSetCellFromScan === 'function') {
            guestCompoundSetCellFromScan(cell);
            return;
         }
        
         const   the_cell = SHOPCELLSS.cell.filter(c=>c.id===cell)

     

              if(the_cell.length){
                $('#the_cell').val(cell)
                $('#place_where').val(the_cell[0].name)
                $('#place_where').prop('readonly',true)
              }
   }
  
  
  const QR_R = "qr_reader"
  let scanner = null
  let barcodeProcessRunning = false
  let barcodeProcessStopping = false

  function html5ProcessConfig() {
    if (window.TbScanCamera && typeof TbScanCamera.qrConfig === 'function') {
      return TbScanCamera.qrConfig()
    }
    const cfg = {
      fps: 10,
      disableFlip: false,
      experimentalFeatures: { useBarCodeDetectorIfSupported: true },
      qrbox: function (viewW, viewH) {
        const size = Math.max(220, Math.floor(Math.min(viewW, viewH) * 0.92))
        return { width: size, height: size }
      }
    }
    if (typeof Html5QrcodeSupportedFormats !== 'undefined') {
      const F = Html5QrcodeSupportedFormats
      cfg.formatsToSupport = [
        F.QR_CODE,
        F.EAN_13,
        F.EAN_8,
        F.CODE_128,
        F.CODE_39,
        F.UPC_A,
        F.UPC_E,
      ].concat(
        [F.CODE_93, F.ITF, F.CODABAR].filter(function (f) { return typeof f === 'number' })
      )
    }
    return cfg
  }

  function getProcessScanner() {
    if (typeof Html5Qrcode === 'undefined' || !document.getElementById(QR_R)) return null
    if (!scanner) scanner = new Html5Qrcode(QR_R)
    return scanner
  }

  function fillFromScannedCode(code) {
    if (typeof getItemsForItems === 'function') {
      getItemsForItems(code)
    } else if ($("#Item_editModal").data('bs.modal')?._isShown) {
      $('#bar_code_place').val(code)
    } else {
      $('#code-ya-bidhaa').val(code)
    }
  }
  
  $('.scan_qr').click(function (e) { 
       const pos = Number($(this).data('pos')) || 0
       $('#livestream_scanner').data('pos',pos)

       SCANCELL = Number($(this).data('shop')) || 0
       if (window.TbBarcode && typeof window.TbBarcode.openFieldCapture === 'function') {
         window.TbBarcode.openFieldCapture({
           onCode: function (code) {
             qr_success(code)
           }
         })
         return
       }
       start_can()
  });


  $('body').on('click','.ScanBarCode',function(e){
    e.preventDefault()
    // One-shot: fill register/edit field or search other-branch item, then close.
    SEARCH_ITM_BY_BARCODE = 0
    if (useHtml5CodeScanner()) {
      if (window.TbBarcode && typeof window.TbBarcode.openFieldCapture === 'function') {
        window.TbBarcode.openFieldCapture({
          onCode: fillFromScannedCode
        })
        return
      }
      start_can()
      return
    }
    $('#livestream_scanner').modal('show')
  })

  
  function start_can(){
    if (window.TbBarcode && typeof window.TbBarcode.openFieldCapture === 'function') {
      window.TbBarcode.openFieldCapture({
        onCode: function (code) { qr_success(code) }
      })
      return
    }
    if (typeof Html5Qrcode === 'undefined') return
    if ($('#livestream_scanner').hasClass('show')) {
        $('#livestream_scanner').modal('hide')
    }
    $('#livestream__qr_scanner').modal('show')
  
          Html5Qrcode.getCameras().then(devices => {
          /**
           * devices would be an array of objects of type:
           * { id: "id", label: "label" }
           */
          if (devices && devices.length) {
              // console.log(devices.length)
              const    len = devices.length, 
              cameraId = devices[0].id;
              // .. use this to start scanning.
              //   console.log(cameraId)
              
              startIt({len,cameraId})
  
  
          // startIt(cameraId)
          }
      }).catch(err => {
          // handle err
      });
  }
  
  function startIt(dt){
  if (barcodeProcessRunning || barcodeProcessStopping) return
  const processScanner = getProcessScanner()
  if (!processScanner) return
  const qrCodeSuccessCallback = (decodedText, decodedResult) => {
      /* handle success */
       beep_play()
       stop_sanning()
       qr_success(decodedResult.decodedText)
  
  };
  const config = html5ProcessConfig()
  const cameraId = 'environment'
  const rootId = QR_R

  function afterStart() {
    barcodeProcessRunning = true
    barcodeProcessStopping = false
    if (window.TbScanCamera && typeof TbScanCamera.enhance === 'function') {
      TbScanCamera.enhance(rootId)
    }
  }

  const startPromise = processScanner.start(cameraId, config, qrCodeSuccessCallback)
  if (startPromise && typeof startPromise.then === 'function') {
    startPromise.then(afterStart).catch(function () {
      processScanner.start(cameraId, { fps: 10, disableFlip: false }, qrCodeSuccessCallback).then(afterStart).catch(function () {
        barcodeProcessRunning = false
        barcodeProcessStopping = false
      })
    })
  } else {
    afterStart()
  }
  
  }
  
  
  
  // stop scanning if is got
  function stop_sanning(){
      if (window.TbScanCamera && typeof TbScanCamera.cleanup === 'function') {
        TbScanCamera.cleanup()
      }
      if (!scanner || !barcodeProcessRunning || barcodeProcessStopping) return
      barcodeProcessStopping = true
      barcodeProcessRunning = false
      try {
        const stopped = scanner.stop()
        if (stopped && typeof stopped.then === 'function') {
          stopped.then(function () {
            barcodeProcessStopping = false
          }).catch(function () {
            barcodeProcessStopping = false
          })
        } else {
          barcodeProcessStopping = false
        }
      } catch (err) {
        barcodeProcessStopping = false
      }
  }
  
  
  
    // Stop once on modal hide (Close buttons use data-dismiss — avoid double stop on click).
    if (!window.TbBarcode) {
      $('#livestream__qr_scanner')
        .off('hide.bs.modal.barcodeprocess')
        .on('hide.bs.modal.barcodeprocess', function () {
          stop_sanning()
        })
    }


//Play the scan audio on catchup
function beep_play() {
    beep_audio_.play();
  }