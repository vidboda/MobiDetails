function defgen_export(genome, vf_id, defgen_url, csrf_token) {
    // send header for flask-wtf crsf security
    $.ajaxSetup({
        beforeSend: function(xhr, settings) {
            if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type) && !this.crossDomain) {
                xhr.setRequestHeader("X-CSRFToken", csrf_token);
            }
        }
    });
    $.ajax({
        type: "POST",
        url: defgen_url,
        data: {
            vfid: vf_id, genome: genome
        }
    })
    .done(function(html) {
        $('#defgen_modal_' + genome).html(html);
        $('#defgen_modal_' + genome).show();
    });
}


function litvar2(litvar_url, csrf_token) {
    //ajax for litvar
    if ($('#dbsnp_id').text() !== '') {
        // send header for flask-wtf crsf security
        $.ajaxSetup({
            beforeSend: function(xhr, settings) {
                if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type) && !this.crossDomain) {
                    xhr.setRequestHeader("X-CSRFToken", csrf_token);
                }
            }
        });
        $.ajax({
            type: "POST",
            url: litvar_url,
            data: {
                rsid: $('#dbsnp_id').text()
            }
        })
        .done(function(html) {
            $("#litvar_data").replaceWith(html);
        });
    }
    else {
        $("#litvar_data").replaceWith('<div class="w3-margin w3-panel w3-pale-yellow w3-leftbar w3-display-container"><p><i>Unfortunately, this variant does not have a dbSNP ID, which is required by LitVar2 for PubMed citations.</i></p><div>');
    }
}


function frog(frog_url, static_path, csrf_token) {
    //ajax for litvar        // send header for flask-wtf crsf security
    $.ajaxSetup({
        beforeSend: function(xhr, settings) {
            if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type) && !this.crossDomain) {
                xhr.setRequestHeader("X-CSRFToken", csrf_token);
            }
        }
    });
    $.ajax({
        type: "POST",
        url: frog_url,
        data: {
            hgnc_id: $('#hgnc_id').text(), hgvs_var: $('#hgvs_genomic_hg19_ncbi_nom').text()
        }
    })
    .done(function(frog_link) {
    if (frog_link !== 'error') {
      var population_table = $('#population_table').DataTable();
      var row_node = population_table.row
        .add([
          "<span class='w3-left-align'>FrOG link:</span>",
          "<span class='w3-left-align'><a href='" + frog_link + "' target='_blank'><img src='"+ static_path + "img/frog.png' height='30'/ alt='" + frog_link +"'></a></a></span>",
          // "<span class='w3-left-align'><a href='" + frog_link + "' target='_blank'>FrOG link</a></span>",
          "<em class='w3-small'>Direct link to the FrOG database if the variant is recorded there (registered users only)</em>"
        ])
        .draw()
        .node();
      $(row_node)
        .find('td')
        .addClass('w3-left-align')
        .css('vertical-align', 'middle');
      // redraw_dt('population_table', false);
    }
    });
}


function lovd(lovd_url, genome, chrom, g_name, csrf_token) {
    // ajax for LOVD
    //send header for flask-wtf crsf security
  $.ajaxSetup({
    beforeSend: function(xhr, settings) {
      if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type) && !this.crossDomain) {
        xhr.setRequestHeader("X-CSRFToken", csrf_token);
      }
    }
  });
    $.ajax({
        type: "POST",
        url: lovd_url,
        data: {
            genome: genome, chrom: chrom, g_name: g_name, c_name: $('#c_name').text(), gene: $('#gene_symbol').text(), ncbi_transcript: $('#nm_acc').text()
        }
    })
    .done(function(html) {
    // selector for datatable
    var population_table = $('#population_table').DataTable();
    // prepare js table from flask html tr
    var new_rows = html.split("$");
    // remove old tr and destroy datatable
    population_table
      .row($("#lovd_feature").parents('tr'))
      .remove()
      .draw()
      .destroy();
    // add new tr and rebuilt datatable
    $.each(new_rows, function(i, item){$('#population_table tbody').append(item);});

    // RNA and protein HGVS
    // get hidden fields in html response and print them in the nomenclature table
    if ($('#lovd_rna_hgvs').text() !== '') {
      // alert($('#lovd_rna_hgvs').html());
      // $('#hgvs_rna_nom').html($('#hgvs_rna_nom').html() + "<br />" + $('#lovd_rna_hgvs').html() + "<div class='w3-tag w3-round w3-blue' style='padding:3px'><div class='w3-tag w3-round w3-blue w3-border w3-border-white'>LOVD</div></div>");
      $('#hgvs_rna_lovd_nom').html($('#lovd_rna_hgvs').html());
      $('#rna_hgvs_lovd_tr').show();
      $('#lovd_rna_hgvs').empty();
      // $('#hgvs_p_name').html($('#hgvs_p_name').html() + "<br />" + $('#lovd_protein_hgvs').html() + "<div class='w3-tag w3-round w3-blue' style='padding:3px'><div class='w3-tag w3-round w3-blue w3-border w3-border-white'>LOVD</div></div>");
      $('#hgvs_np_lovd_nom').html($('#lovd_protein_hgvs').html());
      $('#prot_hgvs_lovd_tr').show();
      $('#lovd_protein_hgvs').empty();
      // $('#rna_hgvs_tr').show();
      var nomenclature_table = $('#nomenclature_table').DataTable();
      nomenclature_table
        .row($("#rna_hgvs_tr").parents('tr'))
        .remove()
        .draw()
        .destroy();
      redraw_dt('nomenclature_table', false);
    }

    redraw_dt('population_table', false);
    });
}


function intervar(intervar_url, csrf_token) {
    // ajax for intervar
    if ($('#dna_type').text() == 'substitution' && $('#segment_type').text() == 'exon' && $('#hgvs_p_name').text() != 'p.(?)' && $('#hgvs_p_name').text() != 'p.(Met1?)') {
        // send header for flask-wtf crsf security
        $.ajaxSetup({
            beforeSend: function(xhr, settings) {
                if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type) && !this.crossDomain) {
                    xhr.setRequestHeader("X-CSRFToken", csrf_token);
                }
            }
        });
        $.ajax({
            type: "POST",
            url: intervar_url,
            data: {
                // genome: $('#genome_19').text(), chrom: $('#chrom_19').text(), pos: $('#pos_19').text(), ref: $('#ref_19').text(), alt: $('#alt_19').text(), gene:$('#gene_symbol').text()
        genome: $('#genome_38').text(), chrom: $('#chrom_38').text(), pos: $('#pos_38').text(), ref: $('#ref_38').text(), alt: $('#alt_38').text(), gene:$('#gene_symbol').text()
            }
        })
        .done(function(html) {
            $('#intervar_data').replaceWith(html);
      redraw_dt('population_table', true);
        });
    }
}


function genebe(genebe_url, csrf_token) {
    // ajax for genebe to get semi-automated ACMG classification
    // send header for flask-wtf crsf security
    $.ajaxSetup({
        beforeSend: function(xhr, settings) {
            if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type) && !this.crossDomain) {
                xhr.setRequestHeader("X-CSRFToken", csrf_token);
            }
        }
    });
    $.ajax({
        type: "POST",
        url: genebe_url,
        data: {
      genome: $('#genome_38').text(), chrom: $('#chrom_38').text(), pos: $('#pos_38').text(), ref: $('#ref_38').text(), alt: $('#alt_38').text(), gene:$('#gene_symbol').text(), ncbi_transcript: $('#nm_acc').text()
        }
    })
    .done(function(html) {
        $('#genebe_data').replaceWith(html);
    redraw_dt('population_table', true);
    });
}


function spliceaivisual(spliceaivisual_url, static_path, caller, csrf_token) {
  // ajax for spliceaivisual
  // send header for flask-wtf crsf security
  $.ajaxSetup({
    beforeSend: function(xhr, settings) {
      if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type) && !this.crossDomain) {
        xhr.setRequestHeader("X-CSRFToken", csrf_token);
      }
    }
  });
  $.ajax({
    type: "POST",
    url: spliceaivisual_url,
    data: {
      chrom: $('#chrom_38').text(), pos: $('#pos_38').text(), ref: $('#ref_38').text(), alt: $('#alt_38').text(), ncbi_transcript: $('#nm_acc').text(), strand: $('#strand').text(), variant_id: $('#variant_id').val(), gene_symbol: $('#gene_symbol').text(), caller: caller
    }
  })
  .done(function(spliceaivisual_response) {
    // $('#igv_com').replaceWith('<span></span>');
    if (spliceaivisual_response == '<p style="color:red">Bad params for SpliceAI-visual.</p>' || spliceaivisual_response == '<p style="color:red">SpliceAI-visual is currently not available for this transcript.</p>' || spliceaivisual_response == '<p style="color:red">Failed to establish a connection to the SpliceAI-visual server.</p>') {
      $('#igv_com').replaceWith(spliceaivisual_response);
      if ($('#morfee_table').length) {
        var options =
          {
            showNavigation: true,
            showRuler: true,
            showCenterGuide: true,
            showCursorTrackingGuide: true,
            //genome: 'hg38',
            locus: 'chr' + $('#chrom_38').text() + ':'+ $('#pos_38').text() + '-' + $('#pos_38').text(),
            reference: {
              id: "hg38",
              name: "Human (GRCh38/hg38)",
              fastaURL: static_path + "resources/genome/hg38.fa.gz",
              indexURL: static_path + "resources/genome/hg38.fa.gz.fai",
              compressedIndexURL: static_path + "resources/genome/hg38.fa.gz.gzi",
              cytobandURL: static_path + "resources/genome/cytoBandIdeo.txt.gz"
            },
            tracks: [
              {
                name: 'MANE transcripts',
                url: static_path + 'resources/mane/MANE.GRCh38.v1.0.refseq.bb',
                indexed: false,
                label: 'MANE transcripts',
              },
              {
                name: 'Refseq Genes',
                url: static_path + 'resources/genome/refGene.txt.gz',
                order: 1000000,
                indexed: false
              }
            ]
          };
        igv.createBrowser(document.getElementById('igv_div'), options)
          .then(function (browser) {
              igv.browser = browser;
              add_morfee_bed_track(static_path, 0)
          });
      }
    }
    // if (spliceaivisual_response == '<p style="color:red">Bad params for SpliceAI-visual.</p>') {
    //   $('#igv_com').replaceWith(spliceaivisual_response);
    // }
    // else if (spliceaivisual_response == '<p style="color:red">SpliceAI-visual is currently not available for this transcript.</p>') {
    //   $('#igv_com').replaceWith(spliceaivisual_response);
    // }
    // else if (spliceaivisual_response == '<p style="color:red">Failed to establish a connection to the SpliceAI-visual server.</p>') {
    //   $('#igv_com').replaceWith(spliceaivisual_response);
    // }
    else {
      $('#igv_com').replaceWith('<span></span>');
      $('#igv_desc').show();
      if (caller == 'automatic') {
        var options =
          {
            showNavigation: true,
            showRuler: true,
            showCenterGuide: true,
            showCursorTrackingGuide: true,
            //genome: 'hg38',
            locus: 'chr' + $('#chrom_38').text() + ':'+ $('#pos_38').text() + '-' + $('#pos_38').text(),
            reference: {
              id: "hg38",
              name: "Human (GRCh38/hg38)",
              fastaURL: static_path + "resources/genome/hg38.fa.gz",
              indexURL: static_path + "resources/genome/hg38.fa.gz.fai",
              compressedIndexURL: static_path + "resources/genome/hg38.fa.gz.gzi",
              cytobandURL: static_path + "resources/genome/cytoBandIdeo.txt.gz"
            },
            tracks: [
              { // compressed version
                name: 'SpliceAI WT ' + $('#nm_acc').text(),
                type: 'wig',
                format: 'bedGraph',
                url: static_path + 'resources/spliceai/transcripts/' + $('#nm_acc').text() + '.bedGraph.gz',
                indexURL: static_path + 'resources/spliceai/transcripts/' + $('#nm_acc').text() + '.bedGraph.gz.tbi',
                removable: false,
                label: 'SpliceAI raw scores for ' + $('#nm_acc').text(),
                roi: [{
                  name: $('#variant_id').text(),
                  url: static_path + 'resources/spliceai/variants/' + $('#variant_id').val() + '.bed',
                  indexed: false,
                  color: "rgba(0, 150, 50, 0.25)"
                }]
              },
              {
                name: 'SpliceAI MT ' + $('#nm_acc').text(),
                type: 'wig',
                format: 'bedgraph',
                url: static_path + 'resources/spliceai/variants/' + $('#variant_id').val() + '.bedGraph.gz',
                indexURL: static_path + 'resources/spliceai/variants/' + $('#variant_id').val() + '.bedGraph.gz.tbi',
                removable: false,
                label: 'SpliceAI raw scores for ' + $('#nm_acc').text(),
                roi: [{
                  name: $('#variant_id').text(),
                  url: static_path + 'resources/spliceai/variants/' + $('#variant_id').val() + '.bed',
                  indexed: false,
                  color: "rgba(220, 20, 60, 0.25)"
                }]           
              },
              {
                name: 'Inserted nucleotides',
                type: 'wig',
                format: 'bedGraph',
                url: static_path + 'resources/spliceai/variants/' + $('#variant_id').val() + '_ins.bedGraph.gz',
                indexURL: static_path + 'resources/spliceai/variants/' + $('#variant_id').val() + '_ins.bedGraph.gz.tbi',
                label: 'Insertion track',
                roi: [{
                  name: $('#variant_id').text(),
                  url: static_path + 'resources/spliceai/variants/' + $('#variant_id').val() + '_ins.bed',
                  indexed: false,
                  color: "rgba(220, 20, 60, 0.25)"
                }]
              },
              {
                name: 'MANE transcripts',
                url: static_path + 'resources/mane/MANE.GRCh38.v1.0.refseq.bb',
                indexed: false,
                label: 'MANE transcripts',
              },
              {
                name: 'Refseq Genes',
                url: static_path + 'resources/genome/refGene.txt.gz',
                order: 1000000,
                indexed: false
              }
            ]
          };
        igv.createBrowser(document.getElementById('igv_div'), options)
          .then(function (browser) {
              igv.browser = browser;
              if (spliceaivisual_response == 'full') {
                // load full transcript track
                add_full_gene_track(static_path);
              }
              if ($('#morfee_table').length) {
                // if we have morfeedb results we should have a bed describing ORFs
                add_morfee_bed_track(static_path, 3);
              }
          });
      }
      else if ($('#igv_div').length && igv.browser) {
        add_full_gene_track(static_path);
      }
      if ($('#spliceai_visual_full_gene').is(':hidden') && spliceaivisual_response == 'ok') {
        $('#spliceai_visual_full_gene').show();
      }
      else {
        $('#spliceai_visual_full_gene').hide();
      }
    }
  });
}


async function add_full_gene_track(static_path) {
  igv.browser.loadTrack({
    name: 'FULL MT SpliceAI ' + $('#nm_acc').text(),
    type: 'wig',
    format: 'bedGraph',
    url: static_path + 'resources/spliceai/variants/' + $('#variant_id').val() + '_full_transcript.bedGraph.gz',
    indexURL: static_path + 'resources/spliceai/variants/' + $('#variant_id').val() + '_full_transcript.bedGraph.gz.tbi',
    label: 'SpliceAI raw scores for full mutant ' + $('#nm_acc').text(),
    removable: false,
    order: 3,
    roi: [{
      name: $('#variant_id').text(),
      url: static_path + 'resources/spliceai/variants/' + $('#variant_id').val() + '.bed',
      indexed: false,
      color: "rgba(220, 20, 60, 0.25)"
    }]
  });
  $('#full_transcript_download').html(' or <a href="' + escape(static_path) + 'resources/spliceai/variants/' + escape($('#variant_id').val()) + '_full_transcript.bedGraph.gz" target="_blank">full mutant transcript</a>');
  $('#spliceai_visual_full_wheel').html('<span></span>');
  $('html').css('cursor', 'default');
}


async function add_morfee_bed_track(static_path, position) {
  igv.browser.loadTrack({
    name: 'upORF: MORFEEDB',
    type: 'annotation',
    format: 'gtf',
    displayMode: "expanded",
    indexed: false,
    autoHeight: true,
    url: static_path + 'resources/morfeedb/variants/' + $('#variant_id').val() + '.gtf',
    label: 'MORFEEDB predicted upORFs for ' + $('#c_name').text(),
    removable: false,
    order: position,
    color: (feature) => {
      var transparency = 0.25
      if (feature.getAttributeValue("Kozak_strength") !== "NA" && feature.getAttributeValue("Kozak_strength") !== "na") {
        if ((feature.getAttributeValue("Kozak_strength") === "moderate" || feature.getAttributeValue("Kozak_strength") === "strong") && (feature.getAttributeValue("Kozak_score") > 0.6)) {
          transparency = 0.75
        }
      }
      if (feature.getAttributeValue("orfSNVs_type") === "uTIS") {
        type_pattern = /^overlapping/;
        // alert(feature.getAttributeValue("type_of_generated_ORF"));
        if (type_pattern.test(feature.getAttributeValue("type_of_generated_ORF"))) {
          return "rgba(153, 0, 0, ".concat(transparency, ")")
        }
        type_pattern = /^not_overlapping/;
        if (type_pattern.test(feature.getAttributeValue("type_of_generated_ORF"))) {
          return "rgba(39, 78, 245, ".concat(transparency, ")")
        }
        return "rgba(60, 179, 113, ".concat(transparency, ")")
      }
      if (feature.getAttributeValue("orfSNVs_type") === "uSTOP") {
        return "rgba(100, 100, 100, ".concat(transparency, ")")
      }
      if (feature.getAttributeValue("orfSNVs_type") === "new_uSTOP") {
        return "rgba(100, 100, 100, ".concat(transparency, ")")
      }
    }
  });
}


function modify_class(variant_id, mobiuser_id, modify_class_url, csrf_token) {
  // ajax to modify variant class
  $('html').css('cursor', 'progress');
  $('.w3-button').css('cursor', 'progress');
  $('.w3-modal').css('cursor', 'progress');
  $('#sub').prop('disabled', true);
  var html_comment = $("#acmg_comment").val().replace(/\r\n|\r|\n/g,"<br />");
  html_comment = escape(html_comment);
  // html_comment = html_comment.replace(/'/g,"\'");
  // alert(html_comment);
  // html_comment = encodeURIComponent(html_comment);
  var acmg = $("#acmg_select").val();
  var class_type = $("#class_type").val();
  // send header for flask-wtf crsf security
  $.ajaxSetup({
    beforeSend: function(xhr, settings) {
      if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type) && !this.crossDomain) {
        xhr.setRequestHeader("X-CSRFToken", csrf_token);
      }
    }
  });
  $.ajax({
    type: "POST",
    url: modify_class_url,
    data: {
        variant_id: variant_id, acmg_select: acmg, acmg_comment: html_comment, class_type: class_type
    }
  })
  .done(function(tr_html) {
    var reg = /something went wrong with the addition of this annotation/;
    if (!reg.test(tr_html)) {
      // if (tr_html !== 'notok') {
      var re = /already_classified/;
      // alert("#" + mobiuser_id + "-" + acmg + "-" + variant_id);
      if ($("#" + mobiuser_id + "-" + acmg + "-" + variant_id + "-" + class_type).length > 0 ) {
        if (!re.test(tr_html)) {
            $("#" + mobiuser_id + "-" + acmg + "-" + variant_id + "-" + class_type).hide();
        }
        // else {
        //     $("#" + mobiuser_id + "-" + acmg + "-" + variant_id).css('font-weight', 'bold');
        // }
      }
      if ($("#already_classified").length > 0) {
        $("#already_classified").remove();
      }
      // var table_class = $('#class_table').DataTable();
      $('#class_table').DataTable().destroy();
      $("#class_table>tbody:last").append(unescape(tr_html));
      $("#" + mobiuser_id + "-" + acmg + "-" + variant_id + "-" + class_type).css('font-weight', 'bold');
      $("#acmg_comment").val('');
      if ($("#no_class").length > 0) {
        // $("#no_class").hide();
        $('#class_table').DataTable()
          .row($('#no_class'))
          .remove()
          .draw()
          .destroy();
      }
      if ($("#owner_username").text() == 'mobidetails' && $("#current_user").text() != 'mobidetails') {
        $("#owner_username").text($("#current_user").text());
      }
      redraw_dt('class_table', false);
    }
    else {
      $("#message_return").html(tr_html);
    }
    $('html').css('cursor', 'default');
    $('.w3-button').css('cursor', 'default');
    $('.w3-modal').css('cursor', 'default');
    $('#sub').prop('disabled', false);
    $("#modify_class_modal").hide();
  });
}


function remove_class(variant_id, mobiuser_id, acmg_class, class_type, remove_class_url, csrf_token) {
  // ajax to remove variant class
  // send header for flask-wtf crsf security
  $.ajaxSetup({
    beforeSend: function(xhr, settings) {
      if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type) && !this.crossDomain) {
        xhr.setRequestHeader("X-CSRFToken", csrf_token);
      }
    }
  });
  $.ajax({
    type: "POST",
    url: remove_class_url,
    data: {
        variant_id: variant_id, acmg_class: acmg_class, class_type: class_type
    }
  })
  .done(function(return_code) {
    if (return_code == 'ok') {
    $('#class_table').DataTable()
      .row($("#" + mobiuser_id + "-" + acmg_class + "-" + variant_id + "-" + class_type))
      .remove()
      .draw();
      // $("#"+mobiuser_id+"-"+acmg_class+"-"+variant_id).remove();
    }
    else {
        $("#message_return").html(return_code);
    }
  });
}


function send_var_message(url, csrf_token) {
  // ajax to send email
  var html_message = $("#message_body").val().replace(/\r\n|\r|\n/g,"<br />");
  // alert(html_message);
  $('html').css('cursor', 'progress');
  $('.w3-button').css('cursor', 'progress');
  $('.w3-modal').css('cursor', 'progress');
  $('#sub_message').prop('disabled', true);
  // send header for flask-wtf crsf security
  $.ajaxSetup({
    beforeSend: function(xhr, settings) {
      if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type) && !this.crossDomain) {
        xhr.setRequestHeader("X-CSRFToken", csrf_token);
      }
    }
  });
    $.ajax({
      type: "POST",
      url: url,
      data: {
        receiver_id: $("#receiver_id").val(), message: html_message, message_object: $("#message_object").text()
      }
    })
    .done(function(return_code) {
      $("#message_return").html(return_code);
      $('html').css('cursor', 'default');
      $('.w3-button').css('cursor', 'default');
      $('.w3-modal').css('cursor', 'default');
      $("#message_modal").hide();
      $('#sub_message').prop('disabled', false);
    });
}


function run_spip(url, variant_id, csrf_token) {
    // send header for flask-wtf crsf security
  $.ajaxSetup({
    beforeSend: function(xhr, settings) {
      if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type) && !this.crossDomain) {
        xhr.setRequestHeader("X-CSRFToken", csrf_token);
      }
    }
  });
  $.ajax({
      type: "POST",
      url: url,
      data: {
          gene_symbol: $('#gene_symbol').text(), nm_acc: $('#nm_acc').text(), c_name: $('#c_name').text(), variant_id: variant_id
      }
  })
  .done(function(spip_result) {
    $("#spip").html(spip_result);
    datatable = $('#spip_summary').DataTable({
      responsive: true,
      dom: 't',
      "order": [],
      buttons: [
            'copy', 'excel', 'pdf'
      ]
    });
    if ($('#spip_interpretation').html() !== 'Not available') {
      datatable = $('#spip_full').DataTable({
        responsive: true,
        dom: 't',
        pageLength: 25,
        "order": []
      });
    }
  });
}

function redraw_dt(dtid, destroy) {
  if (destroy) {
    $('#' + dtid).DataTable().destroy();
  } 
  $('#' + dtid).DataTable({
    responsive: true,
    dom: 't',
    "pageLength": 25,
    "order": []
  });
}

function clingen_evrepo(clingen_evrepo_api_url, variant, contact_url) {
  $.ajax({
    type: "GET",
    url: clingen_evrepo_api_url + "interpretations?hgvs=" + encodeURIComponent(variant),
  })
  .done(function(jsonResponse) {
    if ($.isEmptyObject(jsonResponse.variantInterpretations)) {
      $('#clingen_evrepo').replaceWith("This variant has not yet been assessed by the ClinGen experts groups.");
    }
    else if (! $.isEmptyObject(jsonResponse.variantInterpretations[0].guidelines[0].outcome.label)) {
      var clingen_evrepo_url = jsonResponse.variantInterpretations[0]['@id']
      $('#clingen_evrepo').replaceWith("<a href='" + clingen_evrepo_url.replace("/api/", "/ui/") + "' target='_blank'>" + jsonResponse.variantInterpretations[0].guidelines[0].outcome.label + "</a>");
    }
    else {
      $('#clingen_evrepo').replaceWith("Error when parsing the data from ClinGen: you may want to warn an admin (<a href='" + contact_url + "' target = '_blank'>contact</a>)");
    }
    redraw_dt('population_table', true);
  })
  .fail(function() {
    $('#clingen_evrepo').replaceWith("The ClinGen website is unreachable for some reason.");
    redraw_dt('population_table', true);
  });
}

function spliceai_lookup(spliceai_lookup_url, csrf_token) {
  // ajax for spliceai lookup
  // send header for flask-wtf crsf security
  $.ajaxSetup({
    beforeSend: function(xhr, settings) {
      if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type) && !this.crossDomain) {
        xhr.setRequestHeader("X-CSRFToken", csrf_token);
      }
    }
  });
  $.ajax({
    type: "POST",
    url: spliceai_lookup_url,
    data: {
      variant: "chr" + $('#chrom_38').text() + "-" + $('#pos_38').text() + "-" + $('#ref_38').text() + "-" + $('#alt_38').text(), transcript: $('#nm_acc').text()
    }
  })
  .done(function(spliceai_result) {
  var re = /spliceAI lookup API/;
  if (!re.test(spliceai_result)) {
    var spliceai_split = spliceai_result.split(';');
    $("#spliceai_lookup_ag").html(spliceai_lookup_html(spliceai_split[0]));
    $("#spliceai_lookup_al").html(spliceai_lookup_html(spliceai_split[1]));
    $("#spliceai_lookup_dg").html(spliceai_lookup_html(spliceai_split[2]));
    $("#spliceai_lookup_dl").html(spliceai_lookup_html(spliceai_split[3]));
    $("#spliceai_lookup_ag_tr").show();
    $("#spliceai_lookup_al_tr").show();
    $("#spliceai_lookup_dg_tr").show();
    $("#spliceai_lookup_dl_tr").show();
  }
  else {
    $("#spliceai_lookup_ag").html(spliceai_result);
    $("#spliceai_lookup_ag_tr").show();
  }
  if ($.fn.DataTable.isDataTable('#splicing_table')) {
    redraw_dt('splicing_table', true);
  }
  else {
    redraw_dt('splicing_table', false);
  }
  $('#splicing_table').show();
  $('#spliceai_lookup_wheel').empty();
  $('#spliceai_lookup_button').hide();
  $('html').css('cursor', 'default');
  });
}

function spliceai_lookup_html(spliceai_str) {
  var split_str = spliceai_str.split(" ");
  var totest = parseFloat(split_str[0]);
  if (!isNaN(totest)) {
    if (totest < 0.2) {color_style = '#00A020'}
    else if (totest > 0.8) {color_style = '#FF0000'}
    else if (totest > 0.5) {color_style = '#FF6020'}
    else if (totest > 0.2) {color_style = '#FFA020'}
    return '<span style="color:' + color_style + ';">' + split_str[0] + '</span>&nbsp;<span>' + split_str[1]+ '</span>';
  }
  return spliceai_str;
}

function submit_create_var_g(create_g_url, api_key, current_id, csrf_token) {
  // send header for flask-wtf crsf security
  $.ajaxSetup({
      beforeSend: function(xhr, settings) {
          if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type) && !this.crossDomain) {
              xhr.setRequestHeader("X-CSRFToken", csrf_token);
          }
      }
  });
  $.ajax({
      type: "POST",
      url: create_g_url,
      data: {
          variant_ghgvs: $('#hgvs_strict_genomic_hg38').text() , gene_hgnc: $('#gene_symbol').text(), caller: 'cli', api_key: api_key
      }
  })
  .done(function(var_json) {
    if (var_json.mobidetails_error) {
      $('#result_display').html(var_json.mobidetails_error)
    }
    else if (parseInt(current_id) !== parseInt(var_json.mobidetails_id)) {
      $('#result_display').html("<a href='" + var_json.url + "' target='_blank'>Check this variant on the canonical isoform</a>")
    }
    else {
      $('#result_display').html("Mapping this variant on the canonical isoform of <em>" + encodeURIComponent($('#gene_symbol').text()) + "</em> is not possible.");
    }
  });
}

function clinvar_watch(vf_id, operation, watch_url, csrf_token) {
  var swal_title = 'Add this variant to your clinvar watch list';
  var swalt_text = 'This list of variants will be checked against each new release of ClinVar, and significant changes will be reported by email to you';
  var swal_confirm = 'Yes, add it!';
  var swal_done = 'This pop-up will close automatically.';
  if (operation === 'remove') {
      var swal_title = 'Remove this variant from your clinvar watch list';
      var swalt_text = 'You can add it again later if needed';
      var swal_confirm = 'Yes, remove it!';
  }
  Swal.fire({
    title: swal_title,
    text: swalt_text,
    icon: 'warning',
    showCancelButton: true,
    confirmButtonColor: '#3085d6',
    cancelButtonColor: '#d33',
    confirmButtonText: swal_confirm
  }).then((result) => {
  if (result.isConfirmed) {
    // send header for flask-wtf crsf security
    $.ajaxSetup({
      beforeSend: function(xhr, settings) {
        if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type) && !this.crossDomain) {
            xhr.setRequestHeader("X-CSRFToken", csrf_token);
        }
      }
    });
    $.ajax({
      type: "POST",
      url: watch_url,
      data: {
        vf_id: vf_id, marker: $('#clinvar_watch_span').attr('name'), clinvar_watch: 1
      }
    })
    .done(function() {
      if ($('#clinvar_watch_span').attr('name') === 'mark') {
        $('#clinvar_watch_span').on('click', function() {clinvar_watch(vf_id , 'remove', watch_url, csrf_token)});
        $('#clinvar_watch').toggleClass('fa-heart fa-heart-o');
        $('#clinvar_watch_span').attr('title', 'Unwatch this variant!');
        $('#clinvar_watch_span').attr('name', 'unmark');
        $('#clinvar_watch_heart').show();          
      }
      else {
        $('#clinvar_watch_span').on('click', function() {clinvar_watch(vf_id , 'add', watch_url, csrf_token)});
        $('#clinvar_watch').toggleClass('fa-heart-o fa-heart');
        $('#clinvar_watch_span').attr('title', 'Watch this variant!');
        $('#clinvar_watch_span').attr('name', 'mark');
        $('#clinvar_watch_heart').hide();
      }
    });
    Swal.fire({
              title: 'Done!',
              html: swal_done,
      timer: 1000,
      timerProgressBar: true,
      didOpen: () => {
        Swal.showLoading()
      },
    });
      }
  })
}

function mobideep(mobideep_url, input_scores, graph_position, mobideep_label, csrf_token) {
  // ajax for mobideep
  // send header for flask-wtf crsf security
  // $("#mobideep_score").html(mobideep_url + input_scores);
  $.ajaxSetup({
      beforeSend: function(xhr, settings) {
          if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type) && !this.crossDomain) {
              xhr.setRequestHeader("X-CSRFToken", csrf_token);
          }
      }
  });
  $.ajax({
    type: "POST",
    url: mobideep_url,
    data: {
      mobideep_input_scores: input_scores
    }
  })
  .done(function(html) {
    // add mobideep score in table
    $("#mobideep_score").html(html);
    if ($.fn.DataTable.isDataTable('#noncoding_table')) {
      redraw_dt('noncoding_table', true);
    }
    // update region thresholds with current score on graph
    var raw_score = $('#mobideep_raw').text();
    mobideepChart.data.datasets.forEach((dataset) => {
      if (dataset.label === mobideep_label) {
          // alert(dataset.data[1]);
          dataset.data[graph_position] = raw_score;
      }
    });
    mobideepChart.update();
  });
  $("#mobideep_tr").show();
}


function clingen_id(clingen_reg_url, hgvs_g, mavedb_url, static_path) {
  // ajax for clingenID
  // alert(clingen_reg_url + 'allele?hgvs=' + encodeURIComponent(hgvs_g));
  $.ajax({
      type: "GET",
      url: clingen_reg_url + 'allele?hgvs=' + encodeURIComponent(hgvs_g),
  })
  .done(function(json_object) {
  // add ClingenID in Nomenclature table
  // returned object is already a JSON object
  if (typeof json_object["@id"] === "string") {
    // const clingen_url = json_object["@id"];
    const clingen_id = json_object["@id"].split('/').filter(Boolean).pop();
    var clingen_regexp = /^CA\d+$/;
    // sometimes ID is kindof weird e.g. https://reg.genome.network/allele?hgvs=NC_000007.14%3Ag.55174796_55174798delinsAAC
    if (clingen_id.match(clingen_regexp)) {
      // alert(JSON.stringify({"clingenAlleleIds": [clingen_id]}));
      // check if mavemd has got some results for us
      $.ajax({
        type: "POST",
        url: "https://api.mavedb.org/api/v1/variants/clingen-allele-id-lookups",
        contentType: "application/json; charset=utf-8",
        data: JSON.stringify({"clingenAlleleIds": [clingen_id]})
      })
      .done(function(mavemd_json) {
        // ?searchType=clinGenAlleleId&search=
        if (mavemd_json[0]["exactMatch"] !== null) {
          $("#clingen_id").html("<a href = 'https://reg.clinicalgenome.org/redmine/projects/registry/genboree_registry/by_canonicalid?canonicalid=" + clingen_id + "' rget='_blank'><span>" + clingen_id + "</span></a>&nbsp;&nbsp;&nbsp;&nbsp;<span><a href='" + mavedb_url + "variants/" + clingen_id + "' target='_blank'><img src='"+ static_path + "img/mavemd-logo.png' height='30'/></a></span>");
        }
        else {
          $("#clingen_id").html("<a href = 'https://reg.clinicalgenome.org/redmine/projects/registry/genboree_registry/by_canonicalid?canonicalid=" + clingen_id + "' rget='_blank'><span>" + clingen_id + "</span></a></span>");
        }
      })
      .fail(function() {
        $("#clingen_id").html("<a href = 'https://reg.clinicalgenome.org/redmine/projects/registry/genboree_registry/by_canonicalid?canonicalid=" + clingen_id + "' rget='_blank'><span>" + clingen_id + "</span></a></span>");
      });
      if ($.fn.DataTable.isDataTable('#nomenclature_table')) {
        redraw_dt('nomenclature_table', true);
      }
      $("#clingen_tr").show();
    }
  }
  });
}


// =========================================
// Missense-visual - from JMDSA made with Lumo2
// =========================================
// =========================================
// Missense-visual - GLOBAL VARIABLES TO STORE DATA (CACHED AFTER FIRST LOAD)
// =========================================
let gnomad_data_global = [];
let clinvar_data_global = [];
let ms_visual_url_global = '';

// =========================================
// HELPER: VALIDATE INTEGER INPUT
// =========================================
function validateInteger(value, defaultVal = 0) {
  const num = parseInt(value, 10);
  if (isNaN(num)) {
    console.warn(`Invalid integer input: "${value}", using default: ${defaultVal}`);
    return defaultVal;
  }
  return num;
}

// =========================================
// CALCULATE MEDIAN VALUE
// =========================================
function calculateMedian(array) {
  if (array.length === 0) return null;
  
  const sorted = [...array].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  
  // Even length: average of two middle values
  if (sorted.length % 2 === 0) {
    return (sorted[mid - 1] + sorted[mid]) / 2;
  }
  
  // Odd length: middle value
  return sorted[mid];
}

// =========================================
// MAIN INITIALIZATION FUNCTION (CALL ON PAGE LOAD)
// =========================================
function init_missense_visual(url, csrf_token) {
  ms_visual_url_global = url;
  // Hide result div, show loading indicator
  $("#missense_visual_div").hide();
  $("#missense_visual_wait").show();
  
  fetch_gnomad_and_clinvar(csrf_token);
}

// =========================================
// FETCH DATA VIA AJAX (CALLED ONLY ONCE)
// =========================================
function fetch_gnomad_and_clinvar(csrf_token) {
  const ajax_params = {
    chrom: $('#chrom_38').text(),
    refseq: $('#nm_acc').text(),
    enst: $('#enst').text(),
    strand: $('#strand').text(),
    gene_symbol: $('#gene_symbol').text(),
    dataset: 'gnomad'
  };

  // AJAX 1: Fetch gnomAD data
  // send header for flask-wtf crsf security
  $.ajaxSetup({
      beforeSend: function(xhr, settings) {
          if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type) && !this.crossDomain) {
              xhr.setRequestHeader("X-CSRFToken", csrf_token);
          }
      }
  });
  $.ajax({
    type: "POST",
    url: ms_visual_url_global,
    data: ajax_params,
    dataType: "json"
  })
  .done(function(gnomad_data) {
    gnomad_data_global = gnomad_data;
    console.log(`Loaded ${gnomad_data_global.length} gnomAD variants`);
    // console.log('gnomad_filter_value: ' + $('#gnomad_filter_value').val())
    if (gnomad_data_global.length > 50000) {
      $('#gnomad_filter_value').val(100);
    }
    else if (gnomad_data_global.length > 10000) {
      $('#gnomad_filter_value').val(10);
    }
    else if (gnomad_data_global.length > 1000) {
      $('#gnomad_filter_value').val(1);
    }
    else {
      $('#gnomad_filter_value').val(0);
    }
    // Set dataset for ClinVar query
    ajax_params.dataset = 'clinvar';
    
    if (gnomad_data_global.length > 0) {
        // AJAX 2: Fetch ClinVar data
        $.ajax({
        type: "POST",
        url: ms_visual_url_global,
        data: ajax_params,
        dataType: "json"
        })
        .done(function(clinvar_data) {
        clinvar_data_global = clinvar_data;
        // console.log('--' + $('#clinvar_filter_dropdown').val() + '--');
        if (clinvar_data_global.length > 10000 && $('#clinvar_filter_dropdown').val() === null) {
            $('#clinvar_filter_dropdown').val(2);
        }
        else if (clinvar_data_global.length > 1000 && $('#clinvar_filter_dropdown').val() === null) {
            $('#clinvar_filter_dropdown').val(1);
            // console.log(`Loaded ${clinvar_data_global.length} ClinVar variants`);
        }
        else {
            $('#clinvar_filter_dropdown').val(0);
        }
        console.log(`Loaded ${clinvar_data_global.length} ClinVar variants`);
        
        // First render with default parameters
        const predictor = $('#predictor_dropdown').val() || 'revel';
        const filter_field = $('#gnomad_filter_dropdown').val() || 'AC_joint';
        const filter_threshold = validateInteger($('#gnomad_filter_value').val(), 0);
        
        render_missense_graph(predictor, filter_field, filter_threshold);
        })
        .fail(function(xhr, status, error) {
        console.error("Error fetching ClinVar data:", error);
        alert("Failed to load ClinVar data. Please try again.");
        });
    }
    else {
        console.warn("No gnomAD data");
        $("#missense_visual_wait").hide();
        $('#missense_visual_div').show();
        $('#update_ms_visual_form_div').hide();
        $('#missense_visual_graph').hide();
        $('#no_data_alert').html('<span><strong>Missense-visual could not find any data for this transcript</strong></span>');
        $('#no_data_alert').show();
    }
  })
  .fail(function(xhr, status, error) {
    console.error("Error fetching gnomAD data:", error);
    alert("Failed to load gnomAD data. Please try again.");
  });
}

// =========================================
// RENDER GRAPH WITHOUT AJAX (FAST RE-RENDER)
// =========================================
function render_missense_graph(predictor, filter_field, filter_threshold) {
  // deal with uniprot domain if present
  let target_domain = null;
  // console.log("domaine name length: ", $('#domain_name_1').length);
  // console.log("domaine start length: ", $('#domain_start_1').length);
  // console.log("domaine end length: ", $('#domain_end_1').length);
  if ($('#domain_name_1').length && $('#domain_start_1').length && $('#domain_end_1').length) {
    target_domain = {
      name: $('#domain_name_1').text(),
      start: parseInt($('#domain_start_1').text()),
      end: parseInt($('#domain_end_1').text())
    }
  }
  // console.log("target_domain: ", target_domain);
  // Show loading indicator for quick feedback
  $("#missense_visual_wait").show();
  $("#missense_visual_div").fadeOut(200, function() {
    setTimeout(() => {
      // Collect ALL score values for dynamic y-axis range calculation
      let all_scores = [];
      // Process gnomAD data with filtering
      let x_gnomad = [], y_gnomad = [], texts_gnomad = [], color_vals_raw = [];
      let gnomad_count = 0, clinvar_count = 0;
      
      for (const v of gnomad_data_global) {
        const filter_value = parseFloat(v[filter_field]) || 0;
        const threshold = parseFloat(filter_threshold) || 0;
        
        // Apply threshold filter
        if (filter_value > threshold) {
          if (v[predictor]) {
            const pred_score = parseFloat(v[predictor]);
            
            x_gnomad.push(parseInt(v.aa_position));
            y_gnomad.push(pred_score);
            color_vals_raw.push(filter_value);
            all_scores.push(pred_score);  // Track for y-axis range
            
            texts_gnomad.push(
              `Variant: ${v.aa_change}<br>${predictor} score: ${pred_score.toFixed(3)}<br>gnomAD:<br>Allele count joint: ${v.AC_joint || 0}<br>Allele count genomes: ${v.AC_genomes || 0}<br># homozygous joint: ${v.nhomalt_joint || 0}<br># homozygous genomes: ${v.nhomalt_genomes || 0}`
            );
            gnomad_count++;
          }
        }
      }
      // Calculate median AFTER filtering
      const median_score_gnomad = calculateMedian(all_scores);
      // Check if any variants remain after filtering
      if (color_vals_raw.length === 0) {
        // console.log(predictor);
        if (predictor !== 'revel') {
          // hide graph and form
          $('#missense_visual_graph').hide();
          $('#update_ms_visual_form_div').hide();
          // Insertion: Show div first so it exists in DOM
          $('#missense_visual_div').show();
          
          // Insertion: Ensure graphDiv exists even if empty
          if (!document.getElementById('missense_visual_graph')) {
              $('#missense_visual_div').append('<div id="missense_visual_graph"></div>');
          }
          $('#no_data_text').text(`No variants match the current filter criteria ${predictor}.`);
          $('#no_data_alert').show();
          $('#missense_visual_wait').hide();
          
          return
        } else {
          // no REVEL data, switch to CADD
          $('#predictor_dropdown').val('cadd');
          render_missense_graph('cadd', filter_field, filter_threshold);
          // // For REVEL too, display a clear message
          // $('#missense_visual_div').html(
          //     `<div class="w3-margin w3-panel w3-leftbar">
          //         No variant found for REVEL with these filtering criteria.
          //     </div>`
          // ).show();
        }
        
        console.warn('No variants match the current filter criteria');
        $("#missense_visual_wait").hide();
        return;
      }
      $('#no_data_alert').hide();

      // console.log(`${gnomad_count} gnomAD variants passed filter (threshold: ${threshold})`);
      
      // Create log values for color mapping
      const color_vals_log = color_vals_raw.map(v => Math.log10(v + 1e-9));
      const min_log = Math.min(...color_vals_log);
      const max_log = Math.max(...color_vals_log);
      
      // Process ClinVar data (no filtering)
      let x_clinvar = [], y_clinvar = [], texts_clinvar = [];
      const clinvar_star = {
        'no_assertion_criteria_provided': 0,
        'no_classification_provided': 0,
        'no_classification_for_the_individual_variant': 0,
        'criteria_provided,_single_submitter': 1,
        'criteria provided,_conflicting_classifications': 1,
        'criteria_provided,_multiple_submitters,_no_conflicts': 2,
        'reviewed_by_expert_panel' : 3,
        'practice_guideline': 4
      };
      const clinvar_filter = parseFloat($('#clinvar_filter_dropdown').val() || 0);
      const clinvar_urls = [];
      for (const v of clinvar_data_global) {
        if (v[predictor] && v.aa_position) {
          if (parseFloat(clinvar_star[v.CLNREVSTAT]) >= clinvar_filter) {
            const clinvar_score = parseFloat(v[predictor]);
            x_clinvar.push(parseInt(v.aa_position));
            y_clinvar.push(clinvar_score);
            all_scores.push(clinvar_score);  // Track for y-axis range

            const clinvar_url = (v.variant_id) ? `https://www.ncbi.nlm.nih.gov/clinvar/variation/${v.variant_id}` : 'unknown';
            clinvar_urls.push(clinvar_url); 

            texts_clinvar.push(
              `Variant: ${v.aa_change}<br>` +
              `${predictor} score: ${clinvar_score}<br>` +
              `CLNDN: ${v.CLNDN || 'N/A'}<br>` +
              `CLNREVSTAT: ${v.CLNREVSTAT || 'N/A'}<br>` +
              `CLNSIG: ${v.CLNSIG || 'N/A'}<br><br>` +
              `<span style="color:#8B0000;text-decoration:underline;">
                Click to see this variant on ClinVar →
              </span>`
            );
            // texts_clinvar.push(
            //   `Variant: ${v.aa_change}<br>${predictor} score: ${clinvar_score}<br>CLNDN: ${v.CLNDN || 'N/A'}<br>CLNREVSTAT: ${v.CLNREVSTAT || 'N/A'}<br>CLNSIG: ${v.CLNSIG || 'N/A'}`
            // );
            clinvar_count++;
          }
        }
      }
      // Calculate median AFTER filtering
      const median_score_clinvar = calculateMedian(y_clinvar);
      // Add target variant score to range calculation
      const target_pos = parseInt($("#aa_position_start").text());
      const target_score = parseFloat($('#' + predictor + '_score').text());
      all_scores.push(target_score);

      // Calculate dynamic y-axis range from ALL scores
      const y_min = Math.min(...all_scores);
      const y_max = Math.max(...all_scores);
      const y_range = y_max - y_min;
      
      // Add padding (5% margin on top and bottom) to prevent points touching edges
      const y_min_pad = y_min - (y_range * 0.05);
      const y_max_pad = y_max + (y_range * 0.05);


      // Generate dynamic ticks based on data range
      const max_ac = Math.max(...color_vals_raw);
      const dynamic_ticks = [1, 10, 100, 1000, 10000, 100000].filter(t => t <= max_ac);
      const dynamic_tickvals = dynamic_ticks.map(x => Math.log10(x));
      const dynamic_ticktext = dynamic_ticks.map(String);
      
      // Build trace 1: gnomAD variants
      const trace1 = {
        x: x_gnomad,
        y: y_gnomad,
        mode: 'markers',
        type: 'scatter',
        name: `gnomAD variants (${gnomad_count})`,
        marker: {
          size: 8,
          color: color_vals_log,
          colorscale: 'YlGnBu',
          reversescale: true,
          cmin: min_log,
          cmax: max_log,
          opacity: 1,
          line: { color: 'LightGray', width: 0.5 },
          colorbar: {
            title: filter_field,
            titleside: 'right',
            tickmode: 'array',
            tickvals: dynamic_tickvals,
            ticktext: dynamic_ticktext,
            len: 0.6,
            thickness: 12,
            x: 1.04,
            y: 0.4,
            xpad: 5
          }
        },
        hovertemplate: '<b>%{text}</b><extra></extra>',
        text: texts_gnomad
      };
      
      // Build trace 2: ClinVar P/LP variants
      const trace2 = {
        x: x_clinvar,
        y: y_clinvar,
        mode: 'markers',
        type: 'scatter',
        name: `ClinVar P/LP variants (${clinvar_count})`,
        marker: {
          size: 10,
          color: '#8B0000',
          symbol: 'diamond',
          opacity: 0.9,
          line: { color: 'White', width: 1 }
        },
        hovertemplate: '%{text}<extra></extra>',
        text: texts_clinvar        
      };
      
      // Build trace 3: Target variant (highlighted)
      const target_name = $('#hgvs_p_name').text();
      
      const trace3 = {
        x: [target_pos],
        y: [target_score],
        mode: 'markers',
        type: 'scatter',
        name: target_name,
        marker: {
          size: 24,
          color: 'gold',
          symbol: 'star',
          line: { color: 'White', width: 2 }
        },
        text: `Variant: ${target_name}<br>${predictor} score: ${target_score}`,
        hoverinfo: 'text'
      };

      // Build shapes array for medianes
      const shapes = [];
      const finalTraces = [trace1, trace2, trace3];
      
      if (median_score_gnomad !== null) {
        shapes.push({
          type: 'line',
          xref: 'paper',
          yref: 'y',
          x0: 0,
          y0: median_score_gnomad,
          x1: 1,
          y1: median_score_gnomad,
          line: {
            color: 'blue',
            width: 2,
            dash: 'dash'
          },
          layer: 'above'  // Draw above data points
        });
        // Hidden trace for legend only (don't show visually)
        const trace_legend_gnomad = {
          x: [NaN],  // No actual data point
          y: [NaN],
          mode: 'lines',
          type: 'scatter',
          name: `gnomAD median (${median_score_gnomad?.toFixed(3)})`,
          line: {
            color: 'blue',
            width: 2,
            dash: 'dash'
          },
          hoverinfo: 'none',
          showlegend: true,
          visible: true
        };
        finalTraces.push(trace_legend_gnomad);
      
      }
      
      if (median_score_clinvar !== null) {
        shapes.push({
          type: 'line',
          xref: 'paper',
          yref: 'y',
          x0: 0,
          y0: median_score_clinvar,
          x1: 1,
          y1: median_score_clinvar,
          line: {
            color: '#8B0000',
            width: 2,
            dash: 'dash'
          },
          layer: 'above'  // Draw above data points
        });
        // Hidden trace for legend only (don't show visually)
        const trace_legend_clinvar = {
          x: [NaN],
          y: [NaN],
          mode: 'lines',
          type: 'scatter',
          name: `ClinVar median (${median_score_clinvar?.toFixed(3)})`,
          line: {
            color: '#8B0000',
            width: 2,
            dash: 'dash'
          },
          hoverinfo: 'none',
          showlegend: true,
          visible: true
        };
        finalTraces.push(trace_legend_clinvar);
      }

      const containerWidth = document.getElementById('missense_visual_div').parentElement.offsetWidth; // fallback
      // Build layout
      const layout = {
        title: `Missense visual for ${predictor} score<br><sup>Threshold: ${filter_field}  > ${filter_threshold}</sup>`,
        width: containerWidth - 40,
        xaxis: {
          title: { text: 'Amino acid position' },
          zeroline: true,
          automargin: true
        },
        yaxis: {
          title: { text: `${predictor} score` },
          range: [y_min_pad, y_max_pad],  // DYNAMIC based on data min/max
          autorange: false,  // Disable auto-range when using manual range
          automargin: true
        },
        showlegend: true,
        shapes: shapes,
        annotations: target_domain ? [{ // render UNPROT domain name above the graph
          x: (target_domain.start + target_domain.end) / 2,
          y: 1.02,
          xref: 'x',
          yref: 'paper',
          text: `<b>${target_domain.name}</b>`,
          showarrow: false,
          font: { size: 12, color: '#6d4aff', weight: 'bold' },
          align: 'center'
        }] : [],
        legend: {
          x: 1,
          xanchor: 'left',
          y: 1,
          yanchor: 'top'
        },
        margin: { l: 50, r: 100, t: 60, b: 50 },
        paper_bgcolor: 'white',
        plot_bgcolor: 'white',
        hoverlabel: {
          bgcolor: 'white',
          font: { size: 12 }
        }
      };

      // =========================================
      // Show UNIPROT domain
      // =========================================
      if (target_domain) {
        // Transparent rectangle under the graph to indicate domain position
        shapes.push({
            type: 'rect',
            xref: 'x',
            yref: 'paper',
            x0: target_domain.start,
            x1: target_domain.end,
            y0: 0,
            y1: 1,
            fillcolor: '#6d4aff',
            opacity: 0.15,
            line: {
            width: 2,
            color: '#6d4aff',
            dash: 'dot'
            },
            layer: 'below'
        });
        // small bar under the graph to indicate domain position
        shapes.push({
          type: 'rect',
          xref: 'x',
          yref: 'y',
          x0: target_domain.start,
          x1: target_domain.end,
          y0: y_min_pad,
          y1: y_min_pad + (y_range * 0.05),
          fillcolor: '#6d4aff',
          opacity: 0.8,
          line: { width: 0 },
          layer: 'below'
        });
        
        // Annotation showing the domain name above the graph
        layout.annotations = [{
            x: (target_domain.start + target_domain.end) / 2,
            y: 1.02,  // Just above the top of the plot
            xref: 'x',
            yref: 'paper',
            text: `<b>${target_domain.name}</b>`,
            showarrow: false,
            font: {
            size: 12,
            color: '#6d4aff',
            weight: 'bold'
            },
            align: 'center'
        }];
      }

      const graphDiv = document.getElementById('missense_visual_graph');
      // purge listeners
      Plotly.purge(graphDiv);

      // Render Plotly graph
      Plotly.newPlot('missense_visual_graph', finalTraces, layout);
      // Hide loading indicator, show graph
      $("#missense_visual_wait").hide();
      $(this).fadeIn(300);
      // activate click on clinvar hover to trigger redirect to clinvar page
      graphDiv.on('plotly_click', function(data) {
        const point = data.points[0];
        // Check clinvar trace (index 1 in finalTraces)
        if (point.curveNumber === 1 && clinvar_urls[point.pointIndex]) {
          const url = clinvar_urls[point.pointIndex];
          window.open(url, '_blank', 'noopener,noreferrer');
        }
      });
      if ($('#missense_visual_graph').is(":hidden")) {
        $('#missense_visual_graph').show();
        $('#update_ms_visual_form_div').show();
      }
      // console.log('Test clic ClinVar:', {
      //   nbUrls: clinvar_urls.length,
      //   firstUrl: clinvar_urls[0]
      // });
    }, 50); // Small delay for smooth UX
  });
}




function myAccFunc(acc_id, icon_id) {
    // adapted from https://www.w3schools.com/w3css/tryit.asp?filename=tryw3css_sidebar_accordion
    var x = document.getElementById(acc_id);
    if (x.className.indexOf("w3-show") == -1) {
        // x.className += " w3-show";
        $('#' + acc_id).removeClass("w3-hide").addClass("w3-show");
        x.previousElementSibling.className += " w3-blue";
        $('#' + icon_id).removeClass("fa-caret-right").addClass("fa-caret-down");
    } else {
        // x.className = x.className.replace(" w3-show", "");
        $('#' + acc_id).removeClass("w3-show").addClass("w3-hide");
        x.previousElementSibling.className =
        x.previousElementSibling.className.replace(" w3-blue", "");
        $('#' + icon_id).removeClass("fa-caret-down").addClass("fa-caret-right");
    }
}

// https://stackoverflow.com/questions/5684303/javascript-window-open-pass-values-using-post
// function to send POST form and open it in new window

//function openWindowWithPost(url, data) {
//    var form = document.createElement("form");
//    form.target = "_blank";
//    form.method = "POST";
//    form.action = url;
//    form.style.display = "none";
//
//    for (var key in data) {
//        var input = document.createElement("input");
//        input.type = "hidden";
//        input.name = key;
//        input.value = data[key];
//        form.appendChild(input);
//    }
//
//    document.body.appendChild(form);
//    form.submit();
//    document.body.removeChild(form);
//}

// Lumo2 pdf export from plotly svg
async function safeCaptureGraph(graphId) {
  try {
    // Step 1: Wait for Plotly div to exist
    const plotDiv = document.getElementById(graphId);
    if (!plotDiv) {
      throw new Error('Plot div not found: ' + graphId);
    }
    
    // Step 2: Wait for SVG to be fully rendered
    await new Promise((resolve) => {
      const checkReady = () => {
        const svg = plotDiv.querySelector('.main-svg');
        if (svg && svg.getAttribute('width')) {
          resolve();
        } else if (Date.now() > timeout) {
          resolve();
        } else {
          setTimeout(checkReady, 50);
        }
      };
      
      const timeout = Date.now() + 5000;
      checkReady();
    });
    
    // Step 3: Find the main SVG (THIS IS THE KEY FIX)
    // Based on your debug: first SVG IS the main-svg element
    const svgElement = plotDiv.querySelector('.main-svg');
    
    if (!svgElement) {
      throw new Error('SVG element (.main-svg) not found');
    }
    
    // console.log('Found main-svg element:', svgElement);
    
    // Step 4: Serialize SVG to string
    const serializer = new XMLSerializer();
    const svgString = serializer.serializeToString(svgElement);
    // console.log('SVG serialized, length:', svgString.length);
    
    // Step 5: Convert SVG to Canvas
    const canvas = document.createElement('canvas');
    const width = parseInt(svgElement.getAttribute('width')) || 1537;
    const height = parseInt(svgElement.getAttribute('height')) || 450;
    
    canvas.width = width * 2;  // 2x scale for better resolution
    canvas.height = height * 2;
    
    const ctx = canvas.getContext('2d');
    const img = new Image();
    
    const svgBlob = new Blob([svgString], {type: 'image/svg+xml;charset=utf-8'});
    const url = URL.createObjectURL(svgBlob);
    // console.log('Created SVG blob URL');
    
    return new Promise((resolve) => {
      img.onload = function() {
        console.log('Image loaded successfully');
        ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
        
        // Fill white background (SVG transparent areas become black by default)
        ctx.globalCompositeOperation = 'destination-over';
        ctx.fillStyle = 'white';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        
        const dataUrl = canvas.toDataURL('image/png', 1.0);
        URL.revokeObjectURL(url);
        
        // console.log('✅ Captured PNG dataURL');
        // console.log('Data URL length:', dataUrl.length);
        // console.log('Data URL prefix:', dataUrl.substring(0, 50));
        resolve(dataUrl);
      };
      
      img.onerror = function(error) {
        // console.error('❌ Image load error:', error);
        URL.revokeObjectURL(url);
        resolve(null);
      };
      
      img.src = url;
    });
    
  } catch (error) {
    // console.error('Safe capture error:', error);
    // console.error('Stack:', error.stack);
    return null;
  }
}

// https://www.chartjs.org/docs/latest/general/responsive.html#important-note
function beforePrintHandler () {
  for (var id in Chart.instances) {
    Chart.instances[id].resize();
  }
}

$(document).ready(function() {
  $('#third_br').remove();
  if ($(window).width() < 600) {
      $('#page_menu').remove();
    $('#second_br').remove();
    // hide left menu items
    if ($('#somatic_acc').length) {
        myAccFunc('hg19_acc', 'hg19_icon');
    }
      myAccFunc('hg38_acc', 'hg38_icon');
    if ($('#somatic_acc').length) {
      myAccFunc('somatic_acc', 'somatic_icon');
    }
    if ($('#bonus_acc').length) {
      myAccFunc('bonus_acc', 'bonus_icon');
    }    
      $('#smart_menu').hide();
      $('#openNav').css('visibility', 'visible');
      $('#global_content').animate({marginLeft: '0%'});
      $('#warning_content').animate({marginLeft: '0%'});
      $('#mobile_var_name').show();
      $('#defgen_hg19').remove();
      $('#defgen_hg38').remove();
  }
  else if ($(window).width() < 900) {
    $('#second_br').remove();
    $('#smart_menu').find('a').removeClass('w3-large').addClass('w3-medium');
    $('#smart_menu').find('button').removeClass('w3-large').addClass('w3-medium');
    $('#smart_menu').find('span').removeClass('w3-large').addClass('w3-medium');
    $('#smart_menu').children().removeClass('w3-xxlarge').addClass('w3-medium');
    $('#global_content').animate({marginLeft: '25%'});
      $('#warning_content').animate({marginLeft: '25%'});
      $('#smart_menu').width('25%');
  }
  else if($(window).width() < 1300) {
    $('#smart_menu').find('a').removeClass('w3-large').addClass('w3-medium');
    $('#smart_menu').find('button').removeClass('w3-large').addClass('w3-medium');
    $('#smart_menu').find('span').removeClass('w3-large').addClass('w3-medium');
    $('#smart_menu').children().removeClass('w3-xxlarge').addClass('w3-medium');
    if ($('#login_name').length) {$('#login_name').remove();}
  }
  // press enter in missense-visual form to trigger it
  $('#gnomad_filter_value').keydown(function (e) {
    //alert(e.which);
    if ((e.which && e.which == 13) || (e.keyCode && e.keyCode == 13)) {
      $('#missense_visual_submit_btn').click();
      return false;
    } else {
      return true;
    }
  });

  // transform all tables as datatables
  $('.w3-table').DataTable({
    responsive: true,
    dom: 't',
    "order": [],
  "pageLength": 35,
    //scrollY: 600,
    buttons: [
        'copy', 'excel', 'pdf'
    ]
  });
  // deal with dbscSNV/spliceai table which can be empty
  if (!$('#spliceai_ag_50_tr').length && !$('#spliceai2_summary_tr').length && !$('#no_spliceai2_tr').length && !$('#dbscsnvada').length && !$('#dbscsnvrf').length && !$('#absplice_max').length && !$('#no_absplice_max').length) {
    $('#splicing_table').hide();
    $('#splicing_table').DataTable().destroy();
  }

  // trick to force charts.js script execution and to get canvas in pdf export
  // charts are displayed by default and then quickly hidden
  $('#radar_splicing_modal').hide();
  $('#radar_missense_modal').hide();
  $('#radar_mobideep_modal').hide();

  function convert_dt(config, table_id, table_title, table_title_style, doc) {
    var dt = $('#' + table_id).DataTable();
    var export_opts = config.exportOptions;
    if (table_id === 'spliceai2_outcomes_table') {
      export_opts = $.extend(true, {}, config.exportOptions || {}, {
        format: {
          body: function(val, row, col, node) {
            if (node) {
              var lines = $(node).find('.sai2-cell-line');
              if (lines.length > 0) {
                return $.map(lines, function(el) {
                  return String($(el).text()).replace(/^\s+|\s+$/g, '').replace(/\s+/g, ' ');
                }).join('\n');
              }
              var meta = $(node).find('.sai2-raw-meta');
              if (meta.length > 0 && typeof $(node).clone === 'function') {
                var cloned = $(node).clone();
                var meta_lines = $.map(cloned.find('.sai2-raw-meta').remove(), function(el) {
                  return String($(el).text()).replace(/^\s+|\s+$/g, '').replace(/\s+/g, ' ');
                });
                var main_txt = String(cloned.text()).replace(/^\s+|\s+$/g, '').replace(/\s+/g, ' ');
                if (main_txt) {
                  meta_lines.unshift(main_txt);
                }
                return meta_lines.join('\n');
              }
              return String($(node).text()).replace(/^\s+|\s+$/g, '').replace(/\s+/g, ' ');
            }
            return val;
          }
        }
      });
    }
    var data = dt.buttons.exportData(export_opts);
    // var info = dt.buttons.exportInfo(config);
    var rows = [];
    if (config.header) {
      rows.push($.map(data.header, function(d) {
        return {
          text: typeof d === 'string' ? d : d + '',
          style: 'tableHeader'
        };
      }));
    }
    var overall_threshold = -7
    var noncoding_threshold = -7
    var sai2_min = (typeof sai2_thresholds !== 'undefined' && sai2_thresholds && typeof sai2_thresholds.min === 'number') ? sai2_thresholds.min : 0.1;
    var sai2_mid = Math.max(sai2_min, (typeof sai2_thresholds !== 'undefined' && sai2_thresholds && typeof sai2_thresholds.mid === 'number') ? sai2_thresholds.mid : 0.25);
    var sai2_max = Math.max(sai2_mid, (typeof sai2_thresholds !== 'undefined' && sai2_thresholds && typeof sai2_thresholds.max === 'number') ? sai2_thresholds.max : 0.5);
    for (var i = 0, ien = data.body.length; i < ien; i++) {
      var row_feat = (data.body[i] && data.body[i][0]) ? String(data.body[i][0]) : '';
      var is_sai2_row = (
        table_id === 'spliceai2_outcomes_table' ||
        table_id === 'spliceai2_full_table' ||
        row_feat.indexOf('spliceAI2') !== -1
      );
      rows.push($.map(data.body[i], function(d, cIdx) {
        var color_style = '#000000';
        if (table_title === 'Missense predictions'){
          if (d === 'Damaging' || d === 'Probably Damaging' || d === 'Likely Pathogenic') {color_style = '#FF0000'}
          else if (d === 'Possibly Damaging') {color_style = '#FF6020'}
          else if (d === 'Tolerated' || d === 'Neutral' || d === 'Benign' || d === 'Likely Benign') {color_style = '#00A020'}
        }
        else if (
          table_id === 'splicing_table' ||
          table_id === 'spliceai2_outcomes_table' ||
          table_id === 'spliceai2_full_table' ||
          table_title === 'dbscSNV, SpliceAI and AbSplice' ||
          table_title === 'dbscSNV, SpliceAI, AbSplice and SpliceAI2' ||
          table_title === 'SpliceAI2 predicted outcomes' ||
          table_title === 'SpliceAI2 full predictions'
        ) {
          // we need to split str to get actual spliceAI values
          var split_str = String(d).replace(/^\s+/, '').split(/\s+/);
          var re_sai2 = /^[+-]?\d(\.\d+)?$/;
          var re = /^\d\.\d{2}$/;
          var totest = Math.abs(parseFloat(split_str[0]));
          var is_sai2_score_col = (
            (table_id === 'spliceai2_outcomes_table' && (cIdx === 2 || cIdx === 3)) ||
            (table_id === 'spliceai2_full_table' && cIdx >= 1) ||
            (table_id === 'splicing_table' && cIdx === 1)
          );
          if (is_sai2_row) {
            if (is_sai2_score_col && !isNaN(totest) && totest <= 1.0 && re_sai2.test(split_str[0])) {
              if (totest >= sai2_max) {color_style = '#FF0000'}
              else if (totest >= sai2_mid) {color_style = '#FF6020'}
              else if (totest >= sai2_min) {color_style = '#FFA020'}
              else {color_style = '#00A020'}
            }
          }
          else if (!isNaN(totest) && re.test(split_str[0])) {
            if (totest < 0.2) {color_style = '#00A020'}
            else if (totest > 0.8) {color_style = '#FF0000'}
            else if (totest > 0.5) {color_style = '#FF6020'}
            else if (totest >= 0.2) {color_style = '#FFA020'}
          }
          else if (!isNaN(totest)) {
            if (totest < 0.01) {color_style = '#00A020'}
            else if (totest > 0.2) {color_style = '#FF0000'}
            else if (totest > 0.05) {color_style = '#FF6020'}
            else if (totest >= 0.01) {color_style = '#FFA020'}
          }
        }
        else if (table_title === 'Positions'){
          // we need to split str to get actual metadome values
          var split_str = d.split(/[:-]+/);
          if (split_str[1] === '               highly intolerant       ') {color_style = '#D7191C'}
          else if (split_str[1] === '               intolerant       ') {color_style = '#FF0000'}
          else if (split_str[1] === '               slightly intolerant       ') {color_style = '#00CCBC'}
          else if (split_str[1] === '               neutral       ') {color_style = '#F9D057'}
          else if (split_str[1] === '               slightly tolerant        ') {color_style = '#00CCBC'}
          else if (split_str[1] === '               tolerant       ') {color_style = '#2E64FE'}
          else if (split_str[1] === '               highly tolerant       ') {color_style = '#0404B4'}
        }
        else if (table_title === 'Population frequencies and databases') {
          var re = /Likely[\s_][Bb]enign/;
          if (re.test(d)) {color_style = '#0000A0'}
          re = /^Benign\s?\*{0,4}/;
          if (re.test(d)) {color_style = '#00A020'}
          // re = /^Benign\s?\*{0,4}$/;
          // if (re.test(d)) {color_style = '#00A020'}
          re = /Likely[\s_][Pp]athogenic/;
          if (re.test(d)) {color_style = '#FF6020'}
          // re = /^Pathogenic\s?\*{0,4}$/;
          // if (re.test(d)) {color_style = '#FF0000'}
          re = /^Pathogenic\s?\*{0,4}/;
          if (re.test(d)) {color_style = '#FF0000'}
        }
        else if (table_title === 'Overall predictions'){
          if (d === 'High missense' || d === 'Clinvar pathogenic' || d === 'High splice' || d === 'nonsense' || d === 'frameshift') {color_style = '#FF0000'}
          if (d === 'Moderate missense' || d === 'Moderate splice') {color_style = '#FF6020'}
          if (d === 'Low missense' || d === 'Low splice' || d ==='Splice indel') {color_style = '#FFA020'}
          if (d === 'PhyloP Primates score:') {overall_threshold = 0.304}
          else if (d === 'cactus 241 way phyloP:') {overall_threshold = 1.345}
          if (overall_threshold === -7 && d <= overall_threshold) {color_style = '#FF0000'}
          else if (overall_threshold !== -7) {
            if (d >= overall_threshold) {color_style = '#FF0000'}
          }
        }
        else if (table_title === 'Non coding variants predictions'){
          if (d === 'ReMM:') {noncoding_threshold = 0.961; noncoding_lp = 0.924;}
          else if (d === 'MobiDeep:') {noncoding_threshold = 0.9684; noncoding_lp = 0.6}
          else if (d === 'PromoterAI:') {noncoding_threshold = 0.5}
          if (noncoding_threshold === 0.961) { // ReMM
            if (d >= noncoding_lp && d < noncoding_threshold) {color_style = '#FF6020';}
            else if (d >= noncoding_threshold) {color_style = '#FF0000'}
          }
          else if (noncoding_threshold === 0.9684) { // MobiDeep
            if (/^[0-1]\.\d{4}/.test(d)) {
              let mobideep_raw = d.match(/^([0-1]\.\d{4})/);
              if (mobideep_raw[0] >= noncoding_lp && mobideep_raw[0] < noncoding_threshold) {color_style = '#FF6020';}
              else if (mobideep_raw[0] >= noncoding_threshold) {color_style = '#FF0000'}
            }
          }
          else if (Math.abs(d) >= noncoding_threshold) {color_style = '#FF0000'}
        }
        else if (table_title === 'Classification history' || table_title === 'Epigenetic signature') {
          var split_str = d.split(" ");
          if (split_str[1] === '5') {color_style = '#FF0000'}
          else if (split_str[1] === '4') {color_style = '#FF6020'}
          else if (split_str[1] === '3') {color_style = '#969696'}
          else if (split_str[1] === '2') {color_style = '#0000A0'}
          else if (split_str[1] === '1') {color_style = '#00A020'}
        }
        return {
          text: typeof d === 'string' ? d : d + '',
          style: i % 2 ? 'tableBodyEven'  : 'tableBodyOdd',
          color: color_style
        };
      }));
    }
    if (config.footer && data.footer) {
      rows.push($.map(data.footer, function(d) {
        return {
          text: typeof d === 'string' ? d : d + '',
          style: 'tableFooter'
        };
      }));
    }
    // return rows;
    doc['content'].push(
      " ",
      {text: table_title, style: table_title_style, tocItem: true},
      " ", {
        table: {
          headerRows: 1,
          body: rows
        },
        layout: 'noBorders'
      }
    );
    return doc;
  }
  function addZero(i) {
    if (i < 10) {
      i = "0" + i;
    }
    return i;
  }
  function formatDate() {
    var d = new Date();
    //var x = document.getElementById("demo");
    var h = addZero(d.getHours());
    var m = addZero(d.getMinutes());
    var s = addZero(d.getSeconds());
    var js_date = "MobiDetails accessed " + d.toLocaleDateString();
    var js_time = " - " + h + ":" + m + ":" + s;
    return js_date + js_time;// + "-" h + ":" + m + ":" + s;
  }

  

  // adapted from https://sharepoint.stackexchange.com/questions/234464/datatables-plugin-print-multiple-tables-on-one-page
  // uses pdfMake https://pdfmake.github.io/docs
  // http://pdfmake.org/#/gettingstarted
  // export multiple tables in one single pdf

  $('#ExportPdf').on("click", async function() {
    var config = {
        className: "buttons-pdf buttons-html5",
        customize: null,
        download: "download",
        exportOptions: {},
        extension: ".pdf",
        filename: "*",
        footer: false,
        header: true,
        messageBottom: "*",
        messagetop: "*",
        namespace: ".dt-button-2",
        orientation: "portrait",
        pageSize: "A4",
        title: "*",
    author:"MobiDetails",
    };

    var doc = {
      pageSize: config.pageSize,
      pageOrientation: config.orientation,
      footer: function(currentPage, pageCount) {
        return {
          margin:10,
          alignment: 'right',
          text: currentPage.toString() + ' of ' + pageCount
        }
      },
      header: function() {
        return {
          margin:10,
          alignment: 'right',
          text: formatDate()
        }
      },
      content: [
        " ",
        " ",
        {
          toc: {
            title: {text: "Table of Content", style: 'table_title'},
          }
        },
        " ",
        " ",
        {text: "Click on a page number to get to the corresponding page (i.e. page numbers are clickable ;) ).", pageBreak: "after"}
      ],
      styles: {
        tableHeader: {
          bold: true,
          fontSize: 11,
          color: 'white',
          fillColor: '#2d4154',
          alignment: 'center'
        },
        tableBodyEven: {},
        tableBodyOdd: {
            fillColor: '#f3f3f3'
        },
        damaging: {
          color: '#ff0000'
        },
        tableFooter: {
          bold: true,
          fontSize: 11,
          color: 'white',
          fillColor: '#2d4154'
        },
        title: {
          alignment: 'center',
          fontSize: 14
        },
        table_title: {
          fontSize: 12,
          bold: true,
        },
        table_subtitle: {
          fontSize: 12,
          italics: true,
        },
        message: {},
      },
      defaultStyle: {
        fontSize: 9
      }
    };
    if ($("#nomenclature_table").length) {
      var dt = $('#nomenclature_table').DataTable();
      var info = dt.buttons.exportInfo(config);
      doc = convert_dt(config, "nomenclature_table", "Nomenclatures", "table_title", doc);
    }
    if ($("#position_table").length) {
      doc = convert_dt(config, "position_table", "Positions", "table_title", doc);
    }
    if ($("#population_table").length) {
      doc = convert_dt(config, "population_table", "Population frequencies and databases", "table_title", doc);
    }
    if ($("#functional_table").length) {
      doc = convert_dt(config, "functional_table", "Functional studies", "table_title", doc);
    }
    if ($("#prediction_table").length) {
      doc = convert_dt(config, "prediction_table", "Overall predictions", "table_title", doc);
    }
    if ($("#prediction_table_").length) {
      doc = convert_dt(config, "prediction_table", "Positions", "table_title", doc);
    }
    if ($('#segment_drawing').length) {
      var segment_image = document.querySelector('#segment_drawing').toDataURL();
      doc['content'].push(
        " ",
        {text: "Splicing context and predictions", style: "table_title", tocItem: true},
        " ",
        {image: segment_image, width: 350, alignment: 'center'}
      );
    }
    if ($('#maxent5ss_table').length) {
      doc = convert_dt(config, "maxent5ss_table", "MaxEntScan 5'ss", "table_subtitle", doc);
    }
    if ($('#maxent3ss_table').length) {
      doc = convert_dt(config, "maxent3ss_table", "MaxEntScan 3'ss", "table_subtitle", doc);
    }
    if ($('#spip_summary').length) {
      doc = convert_dt(config, "spip_summary", "SPiP summary", "table_subtitle", doc);
    }
    if ($('#spip_full').length) {
      doc = convert_dt(config, "spip_full", "Full SPiP results", "table_subtitle", doc);
    }
    if ($('#splicing_radar').width() > 0) {
      // transform radars into pdf
      var splicing_radar_image = document.querySelector('#splicing_radar').toDataURL();
      doc['content'].push(
        " ",
        {text: "Splicing radar", style: "table_subtitle"},
        "Values are normalised (0-1), 0 being the less damaging and 1 the most for each predictor.",
        {image: splicing_radar_image, width: 350, alignment: 'center'}
      );
    }
    if ($.fn.DataTable.isDataTable('#splicing_table')) {
      doc = convert_dt(config, "splicing_table", SAI2_PDF_SPLICING_SUBTITLE, "table_subtitle", doc);
    }
    if ($('#absplice_bar').width() > 0) {
      // transform bar charts into pdf
      var absplice_bar_chart = document.querySelector('#absplice_bar').toDataURL();
      doc['content'].push(
        " ",
        {text: "AbSplice tissue prediction", style: "table_subtitle", tocItem: true},
        "The scores represent the probability that a given variant causes aberrant splicing in a given tissue. AbSplice thresholds are defined as 0.01 (low), 0.05 (intermediate), and 0.2 (high).",
        {image: absplice_bar_chart, width: 500, alignment: 'center'}
      );
    }
    if ($.fn.DataTable.isDataTable('#spliceai2_outcomes_table')) {
      doc = convert_dt(config, "spliceai2_outcomes_table", SAI2_PDF_OUTCOMES_SUBTITLE, "table_subtitle", doc);
    }
    var sai2_pdf_svg = get_spliceai2_pdf_svg();
    if (sai2_pdf_svg) {
      doc['content'].push(
        " ",
        {
          unbreakable: true,
          stack: [
            {text: SAI2_PDF_VISUAL_SUBTITLE, style: "table_subtitle", tocItem: true},
            " ",
            {svg: sai2_pdf_svg, width: SAI2_PDF_SVG_WIDTH, alignment: 'center'}
          ]
        },
        " "
      );
    }
    if ($.fn.DataTable.isDataTable('#spliceai2_full_table')) {
      doc = convert_dt(config, "spliceai2_full_table", SAI2_PDF_FULL_SUBTITLE, "table_subtitle", doc);
    }
    if ($('#igv_div').length && igv.browser) {
      // var igv_svg = igv.browser.toSVG();
      doc['content'].push(
        " ",
        {text: "SpliceAI-visual IGV view", style: "table_subtitle", tocItem: true},
        " ",
        " ",
        {svg: igv.browser.toSVG(), width: 500, alignment: 'center'},
        " ",
      );
    }
    if ($('#missense_table').length) {
      doc['content'].push(
        " ",
        {text: "Missense predictions", style: "table_title"},
        " ",
      );
      if ($('#missense_radar').width() > 0) {
        // transform radars into pdf
        var missense_radar_image = document.querySelector('#missense_radar').toDataURL();
        doc['content'].push(
          " ",
          {text: "Missense radar", style: "table_subtitle", tocItem: true},
          "Values are normalised (0-1), 0 being the less damaging and 1 the most for each predictor.",
          {image: missense_radar_image, width: 350, alignment: 'center'}
        );
      }
      // transform missense_visual plotly into pdf
      if ($('#missense_visual_graph').width() > 0) {
        await safeCaptureGraph('missense_visual_graph').then(imageData => {
          if (imageData) {
            // console.log('SUCCESS! Image captured.');
            // console.log('Length:', imageData.length);
            // Add to PDF
            doc['content'].push(
              " ",
              { text: "Missense-visual", style: "table_subtitle", tocItem: true },
              "gnomAD and Clinvar P/LP variants plotted on the protein",
              { image: imageData, width: 500, alignment: 'center' }
            );
          }
        });
      }
      doc = convert_dt(config, "missense_table", "Missense predictions", "table_subtitle", doc);
    }
    if ($('#dbmts_table').length) {
      doc = convert_dt(config, "dbmts_table", "dbMTS results", "table_title", doc);
    }
    // if ($('#morfee_table').length) {
    //   doc = convert_dt(config, "morfee_table", "MORFEE results", "table_title", doc);
    // }
    if ($("#noncoding_table").length) {
      doc = convert_dt(config, "noncoding_table", "Non coding variants predictions", "table_title", doc);
      if ($('#mobideep_radar').width() > 0) {
      // transform radars into pdf
      var mobideep_radar_image = document.querySelector('#mobideep_radar').toDataURL();
      doc['content'].push(
        " ",
        {text: "MobiDeep radar", style: "table_subtitle"},
        "Thresholds are presented per variant location together with the MobiDeep raw score (large blue dot). If the Mobideep score is below the threshold (i.e. in the white area), the variant is predicted as benign. Ns presented for each locations correspond to the number of pathogenic variants (previously hidden to the model) which, with 10Ns benign variants of each location, were used to build the thresholds.",
        {image: mobideep_radar_image, width: 350, alignment: 'center'}
      );
      }
    }
    if ($('#remm_linechart').width() > 0) {
      // transform radars into pdf
      var remm_linechart_image = document.querySelector('#remm_linechart').toDataURL();
      doc['content'].push(
        " ",
        {text: "ReMM scores for deleted positions", style: "table_subtitle", tocItem: true},
        "Below are presented the ReMM score(s) for the positions affected by the deletion. The idea being that if one or several nucleotides with high scores are removed, the deletion is likely to have an impact.",
        {image: remm_linechart_image, width: 350, alignment: 'center'}
      );
    }
    // if ($('#episignature_table').length) {
    //   doc = convert_dt(config, "episignature_table", "Epigenetic signature", "table_title", doc);
    // }
    if ($('#class_table').length) {
      doc = convert_dt(config, "class_table", "Classification history", "table_title", doc);
    }
    // pubmed
    if ($('#list_from_litvar2').length && Array.from(document.getElementById('list_from_litvar2').getElementsByTagName('li')).map(item => item.textContent).length > 0) {
      const articles = $('#hidden_pubmed_results').text().split(';');
      doc['content'].push(
        " ",
        {text: "Pubmed citations", style: "table_title", tocItem: true},
        " ",
        { text: 'Click Me to view details on LitVar2 !', link:  $('#hidden_litvarlink').text() },
        " ",
        { text: $('#intro_litvar').text() },
        {
          ul: Array.from(document.getElementById('list_from_litvar2').getElementsByTagName('li')).map(item => item.textContent),
          pageBreak: 'after'
        }
      );
    }
    else {
      doc['content'].push(
        " ",
        {text: "Pubmed citations", style: "table_title"},
        " ",
        {text: "No Pubmed citations found using LitVar"}
      );
    }
    if ($('#admin_table').length) {
      doc = convert_dt(config, "admin_table", "Administrative data", "table_title", doc);
    }
    if ($('#resource_table').length) {
      doc = convert_dt(config, "resource_table", "Tools and versions", "table_title", doc);
    }


    //get formatted date to report access time
    // info.messageTop = formatDate();
    // optional places for additional data
    if (info.messageTop) {
        doc.content.unshift({
            text: info.messageTop,
            style: 'message',
            margin: [0, 0, 0, 12]
        });
    }
    if (info.messageBottom) {
        doc.content.push({
            text: info.messageBottom,
            style: 'message',
            margin: [0, 0, 0, 12]
        });
    }
    if (info.title) {
        doc.content.unshift({
            text: info.title,
            style: 'title',
            margin: [0, 0, 0, 12]
        });
    }
    if (config.customize) {
        config.customize(doc, config);
    }
    console.log(doc.content )
    // pdfmake comes with datatables
    pdfMake.createPdf(doc).download($('#hgvs_nm_nom').text() + '.pdf');
  });

  if (typeof sai2_visual_data !== 'undefined' && sai2_visual_data && document.getElementById('sai2_svg')) {
    init_spliceai2_visual(sai2_visual_data);
  }
});

/* ==========================================================================
   SpliceAI2-visual Sashimi SVG Renderer (Zero external dependencies)
   ========================================================================== */
var sai2_state = null;
var SAI2_SVG_NS = 'http://www.w3.org/2000/svg';
var SAI2_DEFAULT_READOUT = 'Hover an arc, exon, or site for details; click to filter an outcome (click outside to reset). Drag horizontally or use \u2212 / + to zoom.';

// Horizontal viewport geometry
var SAI2_VB_W = 980;
var SAI2_X_LEFT = 64;
var SAI2_X_RIGHT = 956;
var SAI2_PLOT_W = SAI2_X_RIGHT - SAI2_X_LEFT;
var SAI2_HEADER_Y = 14;
var SAI2_HEADER_RIGHT_RESERVE = 165;
var SAI2_CLIP_Y = 18;

// Vertical track hierarchy: Row 1 Wild-Type (REF) -> Row 2 Mutant (ALT) -> Row 3 1D Sites (ALT) -> Gene model -> Sequence strip
var SAI2_TRACK_TITLE_OFFSET = 5;
var SAI2_WT_Y_TOP = 34;
var SAI2_WT_LANE_H = 84;
var SAI2_WT_Y_BASE = SAI2_WT_Y_TOP + SAI2_WT_LANE_H;
var SAI2_TRACK_GAP = 21;
var SAI2_MUT_Y_TOP = SAI2_WT_Y_BASE + SAI2_TRACK_GAP;
var SAI2_MUT_LANE_H = 88;
var SAI2_MUT_Y_BASE = SAI2_MUT_Y_TOP + SAI2_MUT_LANE_H;
var SAI2_EXON_H = 30;

var SAI2_1D_GAP = 23;
var SAI2_1D_Y_TOP = SAI2_MUT_Y_BASE + SAI2_1D_GAP;
var SAI2_1D_H = 42;
var SAI2_1D_Y_BASE = SAI2_1D_Y_TOP + SAI2_1D_H;
var SAI2_1D_HDR_OFFSET = 6;
var SAI2_1D_HDR_Y = SAI2_1D_Y_TOP - SAI2_1D_HDR_OFFSET;
var SAI2_1D_UNM_TICK_H = 4.5;
var SAI2_1D_ABOLISHED_CY_OFFSET = 2;
var SAI2_1D_ABOLISHED_R = 2.6;
var SAI2_1D_WT_SHIFT_X = 2.5;

var SAI2_GENE_GAP = 30;
var SAI2_GENE_Y = SAI2_1D_Y_BASE + SAI2_GENE_GAP;
var SAI2_GENE_LBL_OFFSET = 21;
var SAI2_GENE_LBL_Y = SAI2_GENE_Y + SAI2_GENE_LBL_OFFSET;
var SAI2_GENE_CDS_H = 13;
var SAI2_GENE_UTR_H = 7;
var SAI2_GENE_PE_H = 12;

var SAI2_VAR_LINE_Y1 = SAI2_CLIP_Y + 2;
var SAI2_VAR_LINE_Y2 = SAI2_GENE_Y - 2;

var SAI2_SEQ_Y_TOP = 354;
var SAI2_SEQ_H = 18;
var SAI2_SEQ_Y_BOT = SAI2_SEQ_Y_TOP + SAI2_SEQ_H;
var SAI2_SEQ_MID_Y = SAI2_SEQ_Y_TOP + SAI2_SEQ_H * 0.5;
var SAI2_SEQ_CARET_PAD = 0.5;
var SAI2_SEQ_TEXT_Y = SAI2_SEQ_Y_TOP + 12.5;
var SAI2_SEQ_ALT_Y = SAI2_SEQ_Y_BOT + 11;

var SAI2_VB_H = SAI2_SEQ_ALT_Y + 3;
var SAI2_CLIP_H = SAI2_VB_H - SAI2_CLIP_Y;
var SAI2_EXPORT_H = SAI2_VB_H + 14;
var SAI2_EXPORT_WM_X = SAI2_X_RIGHT;
var SAI2_EXPORT_WM_Y = SAI2_VB_H + 7;

// Arc & score pill styling / geometry constants
var SAI2_WT_COL = '#718096';
var SAI2_MUT_COL = '#2b6cb0';
var SAI2_GAIN_COL = '#c53030';
var SAI2_ALT_GAIN_COL = '#0f766e';
var SAI2_LOST_COL = '#64748b';
var SAI2_LOST_TXT_COL = '#475569';
var SAI2_LOST_BG = '#f8fafc';
var SAI2_PILL_BG = '#ffffff';
var SAI2_UNM_COL = '#cbd5e1';

var SAI2_PILL_H = 12;
var SAI2_PILL_RX = 0;
var SAI2_PILL_FONT_SIZE = 9.5;
var SAI2_PILL_TEXT_DY = 3.2;
var SAI2_PILL_COLLIDE_HALF_H = 6.5;
var SAI2_PILL_CHAR_HALF_W = 2.85;
var SAI2_PILL_HALF_PAD = 2;
var SAI2_PILL_MIN_HALF_W = 12;
var SAI2_PILL_MIN_VIS_W_ALT = 36;
var SAI2_PILL_MIN_VIS_W_REF = 44;
var SAI2_PILL_FIT_MARGIN = 4;
var SAI2_PILL_DUAL_CLEARANCE = 14;
var SAI2_PILL_TOP_PAD = 6;
var SAI2_PILL_BOT_PAD = 8;

// Standalone SVG & pdfMake PDF export constants
var SAI2_EXPORT_BG_COLOR = '#ffffff';
var SAI2_EXPORT_FONT_FAMILY = 'Arial,sans-serif';
var SAI2_WATERMARK_TEXT = 'MobiDetails - SpliceAI2 Visual';
var SAI2_WATERMARK_FONT_SIZE = '9.5';
var SAI2_WATERMARK_COLOR = '#94a3b8';
var SAI2_PDF_SVG_WIDTH = 500;
var SAI2_PDF_SPLICING_SUBTITLE = 'dbscSNV, SpliceAI, AbSplice and SpliceAI2';
var SAI2_PDF_OUTCOMES_SUBTITLE = 'SpliceAI2 predicted outcomes';
var SAI2_PDF_VISUAL_SUBTITLE = 'SpliceAI2-visual Sashimi view';
var SAI2_PDF_FULL_SUBTITLE = 'SpliceAI2 full predictions';

var SAI2_SEQ_MIN_PX_PER_BP = 7.5;
var SAI2_SEQ_CHUNK_SIZE = 500;
var SAI2_SEQ_RETRY_COOLDOWN_MS = 10000;
var SAI2_BASE_COLORS = {
  A: '#009600',
  C: '#0000cc',
  G: '#d17105',
  T: '#cc0000',
  N: '#777777'
};

function sai2_complement_base(base_ch) {
  var u = String(base_ch || '').toUpperCase();
  if (u === 'A') {
    return 'T';
  }
  if (u === 'T') {
    return 'A';
  }
  if (u === 'C') {
    return 'G';
  }
  if (u === 'G') {
    return 'C';
  }
  return 'N';
}

function sai2_revcomp_seq(seq_str) {
  var s = String(seq_str || '');
  var out = [];
  for (var i = s.length - 1; i >= 0; i--) {
    out.push(sai2_complement_base(s.charAt(i)));
  }
  return out.join('');
}

function sai2_base_color(base_ch) {
  var u = String(base_ch || '').toUpperCase();
  return SAI2_BASE_COLORS[u] || SAI2_BASE_COLORS.N;
}

function sai2_chunk_index(g_pos) {
  return Math.floor((g_pos - 1) / SAI2_SEQ_CHUNK_SIZE);
}

function sai2_chunk_bounds(c_idx) {
  return {
    start: c_idx * SAI2_SEQ_CHUNK_SIZE + 1,
    end: (c_idx + 1) * SAI2_SEQ_CHUNK_SIZE
  };
}

function sai2_lookup_cached_base(g_pos, cache) {
  if (g_pos < 1 || !cache) {
    return null;
  }
  var c_idx = sai2_chunk_index(g_pos);
  var entry = cache[c_idx];
  if (!entry) {
    return undefined;
  }
  if (g_pos < entry.start || g_pos > entry.end) {
    return null;
  }
  var offset = g_pos - entry.start;
  if (offset < 0 || offset >= entry.seq.length) {
    return null;
  }
  return entry.seq.charAt(offset);
}

function sai2_required_ref_chunks(pos, ref_str) {
  var expected = String(ref_str || '').toUpperCase().replace(/\s+/g, '');
  if (!expected || typeof pos !== 'number' || isNaN(pos) || pos < 1) {
    return [];
  }
  var check_len = Math.min(expected.length, SAI2_SEQ_CHUNK_SIZE);
  var c_lo = sai2_chunk_index(pos);
  var c_hi = sai2_chunk_index(pos + check_len - 1);
  var out = [];
  for (var c = c_lo; c <= c_hi; c++) {
    out.push(c);
  }
  return out;
}

function sai2_verify_ref_against_cache(pos, ref_str, cache) {
  var expected = String(ref_str || '').toUpperCase().replace(/\s+/g, '');
  if (!expected || typeof pos !== 'number' || isNaN(pos) || pos < 1) {
    return 'invalid_ref';
  }
  var check_len = Math.min(expected.length, SAI2_SEQ_CHUNK_SIZE);
  for (var k = 0; k < check_len; k++) {
    var base = sai2_lookup_cached_base(pos + k, cache);
    if (base === undefined) {
      return 'pending';
    }
    if (base === null || base.toUpperCase() !== expected.charAt(k)) {
      return 'mismatch';
    }
  }
  return 'ok';
}

function sai2_format_variant_alt(ref_str, alt_str, is_flipped) {
  var ref_u = String(ref_str || '').toUpperCase().replace(/\s+/g, '');
  var alt_u = String(alt_str || '').toUpperCase().replace(/\s+/g, '');
  if (!ref_u || !alt_u) {
    return null;
  }
  if (ref_u.length === 1 && alt_u.length === 1) {
    var alt_disp = is_flipped ? sai2_complement_base(alt_u) : alt_u;
    var ref_disp = is_flipped ? sai2_complement_base(ref_u) : ref_u;
    return {
      kind: 'snv',
      refDisp: ref_disp,
      altDisp: alt_disp,
      label: '\u25b2' + alt_disp,
      color: sai2_base_color(alt_disp)
    };
  }
  if (ref_u.length > 1 && alt_u.length === 1 && ref_u.charAt(0) === alt_u.charAt(0)) {
    var del_plus = ref_u.slice(1);
    var del_disp = is_flipped ? sai2_revcomp_seq(del_plus) : del_plus;
    var del_lbl = del_disp.length <= 4 ? ('del ' + del_disp) : ('del ' + del_disp.length + ' bp');
    return {
      kind: 'del',
      delStartOffset: 1,
      delEndOffset: ref_u.length - 1,
      delDisp: del_disp,
      label: del_lbl,
      color: '#c53030'
    };
  }
  if (ref_u.length === 1 && alt_u.length > 1 && ref_u.charAt(0) === alt_u.charAt(0)) {
    var ins_plus = alt_u.slice(1);
    var ins_disp = is_flipped ? sai2_revcomp_seq(ins_plus) : ins_plus;
    var ins_lbl = ins_disp.length <= 4 ? ('+' + ins_disp) : ('+' + ins_disp.length + ' bp');
    return {
      kind: 'ins',
      insDisp: ins_disp,
      label: ins_lbl,
      color: '#c53030'
    };
  }
  var c_alt_disp = is_flipped ? sai2_revcomp_seq(alt_u) : alt_u;
  var c_ref_disp = is_flipped ? sai2_revcomp_seq(ref_u) : ref_u;
  var c_lbl = c_alt_disp.length <= 6 ? ('ALT: ' + c_alt_disp) : ('ALT: ' + c_alt_disp.length + ' bp');
  return {
    kind: 'complex',
    refDisp: c_ref_disp,
    altDisp: c_alt_disp,
    label: c_lbl,
    color: '#c53030'
  };
}

function sai2_esc_html(raw_text) {
  return String(raw_text == null ? '' : raw_text)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function is_sai2_flipped(state) {
  var st = state || sai2_state;
  if (!st || !st.data) {
    return false;
  }
  return st.data.strand === '-' && st.strand_mode !== 'genomic';
}

function update_sai2_strand_btn() {
  var btn = document.getElementById('sai2_strand_btn');
  var lbl = document.getElementById('sai2_strand_btn_lbl');
  if (!btn || !lbl || !sai2_state || !sai2_state.data) {
    return;
  }
  if (sai2_state.data.strand !== '-') {
    btn.disabled = true;
    btn.className = 'sai2-zoom-btn sai2-strand-btn sai2-btn-disabled';
    lbl.textContent = "5'\u21923' (+)";
    btn.title = "Plus-strand gene: transcript 5'->3' orientation already matches GRCh38 (+)";
    return;
  }
  btn.disabled = false;
  if (sai2_state.strand_mode === 'genomic') {
    btn.className = 'sai2-zoom-btn sai2-strand-btn sai2-btn-active';
    lbl.textContent = 'GRCh38 (+)';
    btn.title = "Showing GRCh38 (+) genomic orientation (click for transcript 5'->3')";
  }
  else {
    btn.className = 'sai2-zoom-btn sai2-strand-btn';
    lbl.textContent = "5'\u21923' (\u2212)";
    btn.title = "Showing transcript 5'->3' orientation (click for GRCh38 (+))";
  }
}

function toggle_spliceai2_strand() {
  if (!sai2_state || !sai2_state.data || sai2_state.data.strand !== '-') {
    return;
  }
  clear_sai2_hover();
  sai2_state.strand_mode = (sai2_state.strand_mode === 'genomic') ? 'transcript' : 'genomic';
  update_sai2_strand_btn();
  render_spliceai2_sashimi();
}

function get_sai2_valid_outcome_set() {
  var valid_set = {};
  var outs = (sai2_state && sai2_state.data && sai2_state.data.outcomes) ? sai2_state.data.outcomes : [];
  for (var i = 0; i < outs.length; i++) {
    if (outs[i] && outs[i].id) {
      valid_set[outs[i].id] = true;
    }
  }
  return valid_set;
}

function get_sai2_el_valid_oids(el) {
  if (!el) {
    return [];
  }
  var raw = (el.dataset && el.dataset.oids !== undefined) ? el.dataset.oids : (el.getAttribute ? el.getAttribute('data-oids') : '');
  if (!raw) {
    return [];
  }
  var valid_set = get_sai2_valid_outcome_set();
  var parts = String(raw).split(',');
  var out = [];
  for (var i = 0; i < parts.length; i++) {
    var oid = parts[i].replace(/^\s+|\s+$/g, '');
    if (oid && valid_set[oid] && out.indexOf(oid) === -1) {
      out.push(oid);
    }
  }
  return out;
}

function get_sai2_exon_oids(exon) {
  var out = [];
  function push_raw(raw_val) {
    if (!raw_val) {
      return;
    }
    var parts = String(raw_val).split(',');
    for (var p = 0; p < parts.length; p++) {
      var id_str = parts[p].replace(/^\s+|\s+$/g, '');
      if (id_str && out.indexOf(id_str) === -1) {
        out.push(id_str);
      }
    }
  }
  var i;
  if (!exon) {
    return out;
  }
  if (exon.pseudo) {
    push_raw(exon.oid);
    return out;
  }
  if (exon.skippedBy && exon.skippedBy.length) {
    for (i = 0; i < exon.skippedBy.length; i++) {
      push_raw(exon.skippedBy[i]);
    }
  }
  if (exon.lostBy && exon.lostBy.length) {
    for (i = 0; i < exon.lostBy.length; i++) {
      push_raw(exon.lostBy[i]);
    }
  }
  if (exon.exts && exon.exts.length) {
    for (i = 0; i < exon.exts.length; i++) {
      push_raw(exon.exts[i].oid);
    }
  }
  if (exon.truncs && exon.truncs.length) {
    for (i = 0; i < exon.truncs.length; i++) {
      push_raw(exon.truncs[i].oid);
    }
  }
  return out;
}

function set_sai2_filter_oid(oid) {
  if (!sai2_state) {
    return;
  }
  var next_oid = oid || 'all';
  if (next_oid !== 'all') {
    var valid_set = get_sai2_valid_outcome_set();
    if (!valid_set[next_oid]) {
      next_oid = 'all';
    }
  }
  sai2_state.filter_oid = next_oid;
  sai2_state.hover_oid = null;
  sai2_state.hover_el = null;
  var tip_el = document.getElementById('sai2_hover_tip');
  if (tip_el) {
    tip_el.style.display = 'none';
  }
  var outcome_select = document.getElementById('sai2_outcome_select');
  if (outcome_select) {
    outcome_select.value = next_oid;
    if (outcome_select.classList) {
      if (next_oid !== 'all') {
        outcome_select.classList.add('sai2-select-active');
      }
      else {
        outcome_select.classList.remove('sai2-select-active');
      }
    }
  }
  apply_sai2_outcome_opacity();
  update_sai2_default_readout();
}

function handle_sai2_svg_click(target_el) {
  if (!sai2_state) {
    return;
  }
  var el = (target_el && target_el.closest) ? target_el.closest('.sai2-interactive') : null;
  var oids = get_sai2_el_valid_oids(el);
  var cur = sai2_state.filter_oid || 'all';
  if (cur === 'all') {
    if (oids.length > 0) {
      set_sai2_filter_oid(oids[0]);
    }
    return;
  }
  var cur_idx = oids.indexOf(cur);
  if (oids.length === 0) {
    set_sai2_filter_oid('all');
  }
  else if (cur_idx === -1) {
    set_sai2_filter_oid(oids[0]);
  }
  else if (oids.length > 1) {
    set_sai2_filter_oid(oids[(cur_idx + 1) % oids.length]);
  }
  else {
    set_sai2_filter_oid('all');
  }
}

function is_sai2_compressed() {
  var sel = document.getElementById('sai2_scale_select');
  return !sel || sel.value === 'compressed';
}

function clamp_sai2_range(lo, hi, b_min, b_max) {
  var max_span = Math.max(1e-6, b_max - b_min);
  var span = Math.min(max_span, Math.max(1e-6, hi - lo));
  if (lo < b_min) {
    return [b_min, b_min + span];
  }
  if (hi > b_max) {
    return [b_max - span, b_max];
  }
  return [lo, hi];
}

function update_sai2_default_readout() {
  var readout = document.getElementById('sai2_readout_left');
  if (!readout || !sai2_state) {
    return;
  }
  if (sai2_state.filter_oid === 'all') {
    readout.textContent = SAI2_DEFAULT_READOUT;
    return;
  }
  var outcomes = sai2_state.data.outcomes || [];
  for (var i = 0; i < outcomes.length; i++) {
    if (outcomes[i].id === sai2_state.filter_oid) {
      var out_item = outcomes[i];
      var sub_text = out_item.jSub ? (' ' + out_item.jSub) : '';
      readout.textContent = out_item.feat + ' ' + out_item.desc + sub_text;
      return;
    }
  }
  readout.textContent = SAI2_DEFAULT_READOUT;
}

function clear_sai2_hover() {
  var tip_el = document.getElementById('sai2_hover_tip');
  if (tip_el) {
    tip_el.style.display = 'none';
  }
  if (!sai2_state) {
    return;
  }
  var had_hover = Boolean(sai2_state.hover_oid || sai2_state.hover_el);
  sai2_state.hover_oid = null;
  sai2_state.hover_el = null;
  if (had_hover) {
    apply_sai2_outcome_opacity();
    update_sai2_default_readout();
  }
}

function schedule_sai2_render() {
  if (!sai2_state || sai2_state.raf_id) {
    return;
  }
  sai2_state.raf_id = window.requestAnimationFrame(function() {
    if (sai2_state) {
      sai2_state.raf_id = null;
      render_spliceai2_sashimi();
    }
  });
}

// Build a single global monotonic compressed coordinate space u(g) <-> g(u) once at init.
// Keeping compressed intron weights invariant across pan/zoom guarantees smooth 1:1 dragging.
function build_sai2_coord_map(data) {
  var exons = data.exons || [];
  var alt_jxns = data.altJxns || [];
  var ref_jxns = data.refJxns || [];
  var sites_1d = data.sites1D || [];

  var var_end = data.pos + Math.max(1, (data.ref || '').length) - 1;
  var dom_min = Math.min(data.fullRegion[0], data.autoRegion[0], data.pos - 200);
  var dom_max = Math.max(data.fullRegion[1], data.autoRegion[1], var_end + 200);
  for (var i = 0; i < exons.length; i++) {
    dom_min = Math.min(dom_min, exons[i].start - 60);
    dom_max = Math.max(dom_max, exons[i].end + 60);
    if (exons[i].exts) {
      for (var ei = 0; ei < exons[i].exts.length; ei++) {
        dom_min = Math.min(dom_min, exons[i].exts[ei].start - 30);
        dom_max = Math.max(dom_max, exons[i].exts[ei].end + 30);
      }
    }
  }
  for (var ja = 0; ja < alt_jxns.length; ja++) {
    dom_min = Math.min(dom_min, alt_jxns[ja].d - 30, alt_jxns[ja].a - 30);
    dom_max = Math.max(dom_max, alt_jxns[ja].d + 30, alt_jxns[ja].a + 30);
  }
  for (var jr = 0; jr < ref_jxns.length; jr++) {
    dom_min = Math.min(dom_min, ref_jxns[jr].d - 30, ref_jxns[jr].a - 30);
    dom_max = Math.max(dom_max, ref_jxns[jr].d + 30, ref_jxns[jr].a + 30);
  }
  for (var si = 0; si < sites_1d.length; si++) {
    dom_min = Math.min(dom_min, sites_1d[si].pos - 40);
    dom_max = Math.max(dom_max, sites_1d[si].pos + 40);
  }
  if (dom_max <= dom_min) {
    dom_max = dom_min + 1000;
  }

  // collect 1:1 uncompressed intervals around exon edges, extensions, variant, and scored sites
  var intervals = [];
  function push_iv(a, b) {
    var lo = Math.max(dom_min, a);
    var hi = Math.min(dom_max, b);
    if (hi > lo) {
      intervals.push([lo, hi]);
    }
  }

  for (var e_idx = 0; e_idx < exons.length; e_idx++) {
    var exon = exons[e_idx];
    if (exon.end - exon.start <= 400) {
      push_iv(exon.start - 55, exon.end + 55);
    }
    else {
      // keep both boundaries of very large exons at 1:1 while letting featureless interiors compress
      push_iv(exon.start - 55, exon.start + 150);
      push_iv(exon.end - 150, exon.end + 55);
    }
    if (exon.exts) {
      for (var xi = 0; xi < exon.exts.length; xi++) {
        push_iv(exon.exts[xi].start - 25, exon.exts[xi].end + 25);
      }
    }
    if (exon.truncs) {
      for (var ti = 0; ti < exon.truncs.length; ti++) {
        push_iv(exon.truncs[ti].start - 25, exon.truncs[ti].end + 25);
      }
    }
  }
  push_iv(data.pos - 55, var_end + 55);
  for (var s_idx = 0; s_idx < sites_1d.length; s_idx++) {
    if (!sites_1d[s_idx].unmeasured) {
      push_iv(sites_1d[s_idx].pos - 40, sites_1d[s_idx].pos + 40);
    }
  }
  for (var j_idx = 0; j_idx < alt_jxns.length; j_idx++) {
    if (!alt_jxns[j_idx].unmeasured) {
      push_iv(alt_jxns[j_idx].d - 30, alt_jxns[j_idx].d + 30);
      push_iv(alt_jxns[j_idx].a - 30, alt_jxns[j_idx].a + 30);
    }
  }

  intervals.sort(function(a, b) {
    return a[0] - b[0];
  });
  var merged = [];
  for (var m = 0; m < intervals.length; m++) {
    if (!merged.length || intervals[m][0] > merged[merged.length - 1][1]) {
      merged.push([intervals[m][0], intervals[m][1]]);
    }
    else {
      merged[merged.length - 1][1] = Math.max(merged[merged.length - 1][1], intervals[m][1]);
    }
  }

  function is_inside_exon(s, e) {
    for (var cx = 0; cx < exons.length; cx++) {
      if (!exons[cx].pseudo && exons[cx].start <= s && e <= exons[cx].end) {
        return true;
      }
    }
    return false;
  }

  var segs = [];
  var cursor = dom_min;
  for (var k = 0; k < merged.length; k++) {
    if (merged[k][0] > cursor) {
      segs.push({ s: cursor, e: merged[k][0], kind: is_inside_exon(cursor, merged[k][0]) ? 'exon_comp' : 'intron_comp' });
    }
    segs.push({ s: merged[k][0], e: merged[k][1], kind: 'uncomp' });
    cursor = merged[k][1];
  }
  if (cursor < dom_max) {
    segs.push({ s: cursor, e: dom_max, kind: is_inside_exon(cursor, dom_max) ? 'exon_comp' : 'intron_comp' });
  }

  var intron_weight_base = exons.length > 8 ? 145 : 200;
  var u_acc = 0;
  for (var p = 0; p < segs.length; p++) {
    var seg = segs[p];
    seg.bp = Math.max(1, seg.e - seg.s);
    if (seg.kind === 'intron_comp') {
      seg.w = Math.min(seg.bp, intron_weight_base + 40 * Math.log10(Math.max(10, seg.bp)));
    }
    else if (seg.kind === 'exon_comp') {
      seg.w = Math.min(seg.bp, 220 + 60 * Math.log10(Math.max(10, seg.bp)));
    }
    else {
      seg.w = seg.bp;
    }
    seg.u0 = u_acc;
    seg.u1 = u_acc + seg.w;
    seg.slope = seg.w / seg.bp;
    u_acc = seg.u1;
  }

  var first_seg = segs[0];
  var last_seg = segs[segs.length - 1];

  function g_to_u(g_pos) {
    if (g_pos <= first_seg.s) {
      return first_seg.u0 + (g_pos - first_seg.s) * first_seg.slope;
    }
    if (g_pos >= last_seg.e) {
      return last_seg.u1 + (g_pos - last_seg.e) * last_seg.slope;
    }
    var lo = 0;
    var hi = segs.length - 1;
    while (lo <= hi) {
      var mid = (lo + hi) >> 1;
      if (g_pos < segs[mid].s) {
        hi = mid - 1;
      }
      else if (g_pos > segs[mid].e) {
        lo = mid + 1;
      }
      else {
        return segs[mid].u0 + (g_pos - segs[mid].s) * segs[mid].slope;
      }
    }
    return last_seg.u1;
  }

  function u_to_g(u_val) {
    if (u_val <= first_seg.u0) {
      return first_seg.s + (u_val - first_seg.u0) / first_seg.slope;
    }
    if (u_val >= last_seg.u1) {
      return last_seg.e + (u_val - last_seg.u1) / last_seg.slope;
    }
    var lo = 0;
    var hi = segs.length - 1;
    while (lo <= hi) {
      var mid = (lo + hi) >> 1;
      if (u_val < segs[mid].u0) {
        hi = mid - 1;
      }
      else if (u_val > segs[mid].u1) {
        lo = mid + 1;
      }
      else {
        return segs[mid].s + (u_val - segs[mid].u0) / segs[mid].slope;
      }
    }
    return last_seg.e;
  }

  return {
    dom_min: dom_min,
    dom_max: dom_max,
    u_total: u_acc,
    segs: segs,
    g_to_u: g_to_u,
    u_to_g: u_to_g
  };
}

function get_sai2_auto_range(data, coord_map, is_comp) {
  if (is_comp && data.coreRegion && data.coreRegion.length === 2) {
    var u_lo = coord_map.g_to_u(data.coreRegion[0]);
    var u_hi = coord_map.g_to_u(data.coreRegion[1]);
    if (u_hi < u_lo) {
      var tmp_u = u_lo;
      u_lo = u_hi;
      u_hi = tmp_u;
    }
    var u_pad = Math.max(40, (u_hi - u_lo) * 0.05);
    var lo_u = Math.max(0, u_lo - u_pad);
    var hi_u = Math.min(coord_map.u_total, u_hi + u_pad);
    if (hi_u <= lo_u) {
      lo_u = 0;
      hi_u = coord_map.u_total;
    }
    return [coord_map.u_to_g(lo_u), coord_map.u_to_g(hi_u)];
  }
  return [data.autoRegion[0], data.autoRegion[1]];
}

function init_spliceai2_visual(data) {
  if (sai2_state && sai2_state.seq_fetch_timer) {
    clearTimeout(sai2_state.seq_fetch_timer);
  }
  var prev_epoch = sai2_state ? (sai2_state.seq_epoch || 0) : 0;
  var coord_map = build_sai2_coord_map(data);
  var init_range = get_sai2_auto_range(data, coord_map, is_sai2_compressed());
  var seq_url_val = (typeof sai2_seq_url !== 'undefined' && sai2_seq_url) ? sai2_seq_url : '';
  var csrf_val = (typeof sai2_csrf_token !== 'undefined' && sai2_csrf_token) ? sai2_csrf_token : '';
  var seq_chrom_val = String(data.chrom || '').replace(/^chr/i, '').replace(/^MT$/i, 'M');
  sai2_state = {
    data: data,
    coord_map: coord_map,
    alt_jxns: assign_sai2_tiers(data.altJxns || []),
    ref_jxns: assign_sai2_tiers(data.refJxns || []),
    filter_oid: 'all',
    hover_oid: null,
    hover_el: null,
    strand_mode: 'transcript',
    view_min: init_range[0],
    view_max: init_range[1],
    is_auto_view: true,
    pointer_down: false,
    dragging: false,
    drag_moved: false,
    drag_is_compressed: true,
    drag_is_flipped: false,
    drag_start_x: 0,
    drag_start_y: 0,
    drag_down_target: null,
    drag_start_range: null,
    raf_id: null,
    seq_url: seq_url_val,
    csrf_token: csrf_val,
    seq_chrom: seq_chrom_val,
    seq_cache: {},
    seq_inflight: {},
    seq_failed_chunks: {},
    seq_unavailable: false,
    seq_ref_verified: null,
    seq_ref_error: null,
    seq_fetch_timer: null,
    seq_epoch: prev_epoch + 1
  };

  // populate outcome filter dropdown
  var outcome_select = document.getElementById('sai2_outcome_select');
  if (outcome_select) {
    while (outcome_select.firstChild) {
      outcome_select.removeChild(outcome_select.firstChild);
    }
    var opt_all = document.createElement('option');
    opt_all.value = 'all';
    opt_all.textContent = 'All predicted events (' + data.outcomes.length + ')';
    outcome_select.appendChild(opt_all);

    for (var i = 0; i < data.outcomes.length; i++) {
      var out_item = data.outcomes[i];
      var opt = document.createElement('option');
      opt.value = out_item.id;
      var score_tag = '';
      if (out_item.jDelta && out_item.jDelta !== '-') {
        score_tag = ' [' + out_item.jDelta + ']';
      }
      else if (out_item.sDelta && out_item.sDelta !== '-') {
        score_tag = ' [' + out_item.sDelta + ']';
      }
      var label_txt = out_item.optLabel || out_item.feat.replace(/:$/, '');
      opt.textContent = label_txt + score_tag;
      outcome_select.appendChild(opt);
    }
    outcome_select.addEventListener('change', function(ev) {
      set_sai2_filter_oid(ev.target.value);
    });
  }

  var scale_select = document.getElementById('sai2_scale_select');
  if (scale_select) {
    scale_select.addEventListener('change', function() {
      clear_sai2_hover();
      if (sai2_state && sai2_state.is_auto_view) {
        var auto_rng = get_sai2_auto_range(sai2_state.data, sai2_state.coord_map, is_sai2_compressed());
        sai2_state.view_min = auto_rng[0];
        sai2_state.view_max = auto_rng[1];
      }
      render_spliceai2_sashimi();
    });
  }

  var svg = document.getElementById('sai2_svg');
  if (svg) {
    svg.setAttribute('viewBox', '0 0 ' + SAI2_VB_W + ' ' + SAI2_VB_H);
    function end_sai2_drag(allow_click, ev) {
      if (!sai2_state) {
        return;
      }
      var was_down = Boolean(sai2_state.pointer_down);
      var was_dragged = Boolean(sai2_state.dragging || sai2_state.drag_moved);
      var down_target = sai2_state.drag_down_target;
      sai2_state.pointer_down = false;
      sai2_state.dragging = false;
      sai2_state.drag_moved = false;
      sai2_state.drag_down_target = null;
      svg.classList.remove('sai2-dragging');
      if (was_dragged && sai2_state.seq_fetch_timer) {
        sai2_schedule_seq_fetch(sai2_state);
      }
      if (allow_click && was_down && !was_dragged) {
        var ev_target = (ev && ev.target) ? ev.target : null;
        var inside_svg = Boolean(ev_target && (ev_target === svg || (typeof svg.contains === 'function' && svg.contains(ev_target))));
        var click_target = inside_svg ? ev_target : down_target;
        var tip_el = document.getElementById('sai2_hover_tip');
        if (tip_el) {
          tip_el.style.display = 'none';
        }
        handle_sai2_svg_click(click_target);
      }
    }

    // ctrl/meta + wheel pointer-anchored smooth zoom
    svg.addEventListener('wheel', function(ev) {
      if (!ev.ctrlKey && !ev.metaKey) {
        return;
      }
      ev.preventDefault();
      if (!ev.deltaY) {
        return;
      }
      var delta_px = ev.deltaMode === 1 ? (ev.deltaY * 16) : (ev.deltaMode === 2 ? (ev.deltaY * 120) : ev.deltaY);
      var factor = Math.pow(1.0025, Math.max(-140, Math.min(140, delta_px)));
      var rect = svg.getBoundingClientRect();
      var mx_svg = (ev.clientX - rect.left) * (SAI2_VB_W / Math.max(200, rect.width));
      var is_flipped = is_sai2_flipped(sai2_state);
      var anchor_frac = is_flipped ? ((SAI2_X_RIGHT - mx_svg) / SAI2_PLOT_W) : ((mx_svg - SAI2_X_LEFT) / SAI2_PLOT_W);
      zoom_spliceai2_plot(factor, anchor_frac);
    }, { passive: false });

    // horizontal 1:1 drag-to-pan in active coordinate space; short <= 4 px press triggers click-to-filter
    svg.addEventListener('mousedown', function(ev) {
      if (ev.button !== 0 || !sai2_state) {
        return;
      }
      ev.preventDefault();
      var is_comp = is_sai2_compressed();
      var cm = sai2_state.coord_map;
      sai2_state.pointer_down = true;
      sai2_state.dragging = false;
      sai2_state.drag_moved = false;
      sai2_state.drag_is_compressed = is_comp;
      sai2_state.drag_is_flipped = is_sai2_flipped(sai2_state);
      sai2_state.drag_start_x = ev.clientX;
      sai2_state.drag_start_y = ev.clientY || 0;
      sai2_state.drag_down_target = ev.target || null;
      sai2_state.drag_start_range = is_comp
        ? [cm.g_to_u(sai2_state.view_min), cm.g_to_u(sai2_state.view_max)]
        : [sai2_state.view_min, sai2_state.view_max];
    });

    window.addEventListener('mousemove', function(ev) {
      if (!sai2_state || !sai2_state.pointer_down) {
        return;
      }
      if (typeof ev.buttons === 'number' && (ev.buttons & 1) === 0) {
        end_sai2_drag(false);
        return;
      }
      var dx_raw = ev.clientX - sai2_state.drag_start_x;
      var dy_raw = (ev.clientY || 0) - sai2_state.drag_start_y;
      if (!sai2_state.dragging) {
        if (Math.abs(dx_raw) <= 4 && Math.abs(dy_raw) <= 4) {
          return;
        }
        sai2_state.dragging = true;
        sai2_state.drag_moved = true;
        sai2_state.is_auto_view = false;
        clear_sai2_hover();
        svg.classList.add('sai2-dragging');
      }
      var rect = svg.getBoundingClientRect();
      var dx_svg = dx_raw * (SAI2_VB_W / Math.max(200, rect.width));
      var dx_frac = dx_svg / SAI2_PLOT_W;
      var start_lo = sai2_state.drag_start_range[0];
      var start_hi = sai2_state.drag_start_range[1];
      var span = start_hi - start_lo;
      var sign = sai2_state.drag_is_flipped ? 1 : -1;
      var shift = sign * dx_frac * span;
      var cm = sai2_state.coord_map;
      if (sai2_state.drag_is_compressed) {
        var clamped_u = clamp_sai2_range(start_lo + shift, start_hi + shift, 0, cm.u_total);
        sai2_state.view_min = cm.u_to_g(clamped_u[0]);
        sai2_state.view_max = cm.u_to_g(clamped_u[1]);
      }
      else {
        var clamped_g = clamp_sai2_range(start_lo + shift, start_hi + shift, cm.dom_min, cm.dom_max);
        sai2_state.view_min = clamped_g[0];
        sai2_state.view_max = clamped_g[1];
      }
      schedule_sai2_render();
    });

    window.addEventListener('mouseup', function(ev) {
      end_sai2_drag(true, ev);
    });
    window.addEventListener('blur', function() {
      end_sai2_drag(false);
    });
    document.addEventListener('visibilitychange', function() {
      end_sai2_drag(false);
    });

    // delegated hover tooltips and cross-highlighting (attached once, suppressed during drag)
    svg.addEventListener('mousemove', function(ev) {
      if (!sai2_state || sai2_state.dragging) {
        return;
      }
      var el = (ev.target && ev.target.closest) ? ev.target.closest('.sai2-interactive') : null;
      if (!el) {
        if (sai2_state.hover_el) {
          clear_sai2_hover();
        }
        return;
      }
      var tip_el = document.getElementById('sai2_hover_tip');
      if (el !== sai2_state.hover_el) {
        sai2_state.hover_el = el;
        if (tip_el) {
          tip_el.textContent = el.dataset.tip || '';
          tip_el.style.display = 'block';
        }
        var readout = document.getElementById('sai2_readout_left');
        if (readout && el.dataset.tip) {
          readout.textContent = el.dataset.tip;
        }
        var next_oid = null;
        if (el.dataset.oids) {
          var oids = el.dataset.oids.split(',');
          if (sai2_state.filter_oid === 'all' || oids.indexOf(sai2_state.filter_oid) === -1) {
            if (oids[0]) {
              next_oid = oids[0];
            }
          }
        }
        if (next_oid !== sai2_state.hover_oid) {
          sai2_state.hover_oid = next_oid;
          apply_sai2_outcome_opacity();
        }
      }
      if (tip_el) {
        var wrap_rect = svg.parentElement.getBoundingClientRect();
        tip_el.style.left = Math.max(6, Math.min(wrap_rect.width - 320, ev.clientX - wrap_rect.left + 12)) + 'px';
        tip_el.style.top = Math.max(4, ev.clientY - wrap_rect.top - 36) + 'px';
      }
    });

    svg.addEventListener('mouseleave', clear_sai2_hover);
  }

  update_sai2_strand_btn();
  render_spliceai2_sashimi();
}

function zoom_spliceai2_plot(factor, anchor_frac) {
  if (!sai2_state) {
    return;
  }
  clear_sai2_hover();
  sai2_state.is_auto_view = false;
  var data = sai2_state.data;
  var cm = sai2_state.coord_map;
  var is_comp = is_sai2_compressed();

  var lo = is_comp ? cm.g_to_u(sai2_state.view_min) : sai2_state.view_min;
  var hi = is_comp ? cm.g_to_u(sai2_state.view_max) : sai2_state.view_max;
  var b_min = is_comp ? 0 : cm.dom_min;
  var b_max = is_comp ? cm.u_total : cm.dom_max;
  var max_span = Math.max(1e-6, b_max - b_min);
  var cur_span = Math.max(1e-6, hi - lo);
  var min_span = Math.min(max_span, 40);
  // never zoom out when clicking Zoom + after a cross-scale switch
  var eff_min = factor < 1 ? Math.min(cur_span, min_span) : min_span;
  var new_span = Math.max(eff_min, Math.min(max_span, cur_span * factor));

  var frac;
  if (typeof anchor_frac === 'number' && !isNaN(anchor_frac)) {
    frac = Math.max(0, Math.min(1, anchor_frac));
  }
  else {
    var var_coord = is_comp ? cm.g_to_u(data.pos) : data.pos;
    if (var_coord >= lo && var_coord <= hi) {
      frac = (var_coord - lo) / cur_span;
    }
    else {
      frac = 0.5;
    }
  }

  var anchor_val = lo + frac * cur_span;
  var clamped = clamp_sai2_range(anchor_val - frac * new_span, anchor_val + (1 - frac) * new_span, b_min, b_max);
  if (is_comp) {
    sai2_state.view_min = cm.u_to_g(clamped[0]);
    sai2_state.view_max = cm.u_to_g(clamped[1]);
  }
  else {
    sai2_state.view_min = clamped[0];
    sai2_state.view_max = clamped[1];
  }
  schedule_sai2_render();
}

function zoom_spliceai2_base() {
  if (!sai2_state) {
    return;
  }
  clear_sai2_hover();
  sai2_state.is_auto_view = false;
  var data = sai2_state.data;
  var cm = sai2_state.coord_map;
  var ref_len = Math.max(1, (data.ref || '').length);
  var center = data.pos + Math.floor((ref_len - 1) / 2);
  var clamped = clamp_sai2_range(center - 45, center + 45, Math.max(1, cm.dom_min), cm.dom_max);
  sai2_state.view_min = clamped[0];
  sai2_state.view_max = clamped[1];
  render_spliceai2_sashimi();
}

function reset_spliceai2_zoom() {
  if (!sai2_state) {
    return;
  }
  clear_sai2_hover();
  var auto_rng = get_sai2_auto_range(sai2_state.data, sai2_state.coord_map, is_sai2_compressed());
  sai2_state.view_min = auto_rng[0];
  sai2_state.view_max = auto_rng[1];
  sai2_state.is_auto_view = true;
  render_spliceai2_sashimi();
}

function full_spliceai2_zoom() {
  if (!sai2_state) {
    return;
  }
  clear_sai2_hover();
  sai2_state.is_auto_view = false;
  sai2_state.view_min = sai2_state.data.fullRegion[0];
  sai2_state.view_max = sai2_state.data.fullRegion[1];
  render_spliceai2_sashimi();
}

function sanitize_sai2_pdf_svg_markup(svg_markup) {
  return String(svg_markup || '')
    .replace(/<title>[\s\S]*?<\/title>/g, '')
    .replace(/\u2192/g, '-&gt;')
    .replace(/\u25b2/g, '^');
}

function sanitize_sai2_pdf_dom_node(root_el) {
  if (!root_el) {
    return;
  }
  if (typeof root_el.querySelectorAll === 'function') {
    var titles = root_el.querySelectorAll('title');
    for (var t = 0; t < titles.length; t++) {
      if (titles[t].parentNode) {
        titles[t].parentNode.removeChild(titles[t]);
      }
    }
  }
  function walk_text(node) {
    if (!node) {
      return;
    }
    if (node.nodeType === 3 && typeof node.nodeValue === 'string') {
      node.nodeValue = node.nodeValue.replace(/\u2192/g, '->').replace(/\u25b2/g, '^');
      return;
    }
    var kids = node.childNodes;
    if (kids && kids.length) {
      for (var i = 0; i < kids.length; i++) {
        walk_text(kids[i]);
      }
    }
  }
  walk_text(root_el);
}

// Shared SVG clone/serializer for both standalone .svg download and pdfMake PDF export
function build_spliceai2_export_svg(options) {
  var opts = options || {};
  var for_pdf = Boolean(opts.forPdf);
  var svg = document.getElementById('sai2_svg');
  if (!svg || !sai2_state) {
    return null;
  }
  var has_content = Boolean(
    (svg.innerHTML && String(svg.innerHTML).replace(/\s+/g, '')) ||
    (svg.childNodes && svg.childNodes.length) ||
    (svg.children && svg.children.length)
  );
  if (!has_content) {
    return null;
  }
  clear_sai2_hover();

  var export_h = for_pdf ? SAI2_VB_H : SAI2_EXPORT_H;
  var clone = svg.cloneNode(true);
  clone.setAttribute('xmlns', SAI2_SVG_NS);
  clone.setAttribute('viewBox', '0 0 ' + SAI2_VB_W + ' ' + export_h);
  clone.setAttribute('width', String(SAI2_VB_W));
  clone.setAttribute('height', String(export_h));
  clone.removeAttribute('style');
  if (clone.classList && typeof clone.classList.remove === 'function') {
    clone.classList.remove('sai2-dragging');
  }

  // prepend a crisp white background so standalone viewers and PDF canvases never render transparency as dark
  var bg_rect = document.createElementNS(SAI2_SVG_NS, 'rect');
  bg_rect.setAttribute('x', '0');
  bg_rect.setAttribute('y', '0');
  bg_rect.setAttribute('width', String(SAI2_VB_W));
  bg_rect.setAttribute('height', String(export_h));
  bg_rect.setAttribute('fill', SAI2_EXPORT_BG_COLOR);
  clone.insertBefore(bg_rect, clone.firstChild);

  if (!for_pdf) {
    // append subtle watermark only on standalone exported SVG files
    var wm_text = document.createElementNS(SAI2_SVG_NS, 'text');
    wm_text.setAttribute('x', String(SAI2_EXPORT_WM_X));
    wm_text.setAttribute('y', String(SAI2_EXPORT_WM_Y));
    wm_text.setAttribute('text-anchor', 'end');
    wm_text.setAttribute('font-family', SAI2_EXPORT_FONT_FAMILY);
    wm_text.setAttribute('font-size', SAI2_WATERMARK_FONT_SIZE);
    wm_text.setAttribute('fill', SAI2_WATERMARK_COLOR);
    wm_text.textContent = SAI2_WATERMARK_TEXT;
    clone.appendChild(wm_text);
  }
  else {
    sanitize_sai2_pdf_dom_node(clone);
  }

  var serialized = '';
  if (typeof XMLSerializer !== 'undefined') {
    var serializer = new XMLSerializer();
    serialized = serializer.serializeToString(clone);
  }
  if (!serialized || serialized.indexOf('viewBox=') === -1) {
    var bg_markup = '<rect x="0" y="0" width="' + SAI2_VB_W + '" height="' + export_h + '" fill="' + SAI2_EXPORT_BG_COLOR + '"/>';
    var wm_markup = for_pdf ? '' : ('<text x="' + SAI2_EXPORT_WM_X + '" y="' + SAI2_EXPORT_WM_Y + '" text-anchor="end" font-family="' + SAI2_EXPORT_FONT_FAMILY + '" font-size="' + SAI2_WATERMARK_FONT_SIZE + '" fill="' + SAI2_WATERMARK_COLOR + '">' + SAI2_WATERMARK_TEXT + '</text>');
    serialized = '<svg xmlns="' + SAI2_SVG_NS + '" viewBox="0 0 ' + SAI2_VB_W + ' ' + export_h + '" width="' + SAI2_VB_W + '" height="' + export_h + '">' + bg_markup + (clone.innerHTML || '') + wm_markup + '</svg>';
  }
  if (for_pdf) {
    return sanitize_sai2_pdf_svg_markup(serialized);
  }
  return '<?xml version="1.0" encoding="UTF-8"?>\n' + serialized;
}

function get_spliceai2_pdf_svg() {
  return build_spliceai2_export_svg({ forPdf: true });
}

// Export the exact currently displayed Sashimi view (filter, scale, and zoom) as a standalone SVG file
function download_spliceai2_svg() {
  var svg_str = build_spliceai2_export_svg({ forPdf: false });
  if (!svg_str) {
    return;
  }
  var blob = new Blob([svg_str], { type: 'image/svg+xml;charset=utf-8' });
  var url = URL.createObjectURL(blob);

  var base_name = '';
  var nom_el = document.getElementById('hgvs_nm_nom');
  if (nom_el && nom_el.textContent) {
    base_name = String(nom_el.textContent).replace(/^\s+|\s+$/g, '');
  }
  else {
    base_name = sai2_state.data.cName || 'spliceai2_visual';
  }
  if (sai2_state.filter_oid && sai2_state.filter_oid !== 'all') {
    base_name += '_' + sai2_state.filter_oid;
  }
  var safe_name = base_name.replace(/[^A-Za-z0-9._+-]+/g, '_') + '_spliceai2.svg';

  var link = document.createElement('a');
  link.href = url;
  link.download = safe_name;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  setTimeout(function() {
    URL.revokeObjectURL(url);
  }, 500);
}

// Build unclamped genomic-to-SVG mapper using the precomputed global compressed coordinate space
function build_spliceai2_scale(state, g_min, g_max, x_left, x_right, is_compressed, is_flipped_opt) {
  var data = state.data;
  var cm = state.coord_map;
  var plot_w = x_right - x_left;
  var is_flipped = (typeof is_flipped_opt === 'boolean') ? is_flipped_opt : is_sai2_flipped(state);
  var forward_map;

  if (!is_compressed) {
    var g_span = Math.max(1e-6, g_max - g_min);
    forward_map = function(g_pos) {
      return x_left + ((g_pos - g_min) / g_span) * plot_w;
    };
  }
  else {
    var u_min = cm.g_to_u(g_min);
    var u_max = cm.g_to_u(g_max);
    var u_span = Math.max(1e-6, u_max - u_min);
    forward_map = function(g_pos) {
      return x_left + ((cm.g_to_u(g_pos) - u_min) / u_span) * plot_w;
    };
  }

  var map_fn = function(g_pos) {
    return is_flipped ? (x_left + x_right - forward_map(g_pos)) : forward_map(g_pos);
  };
  map_fn.flipped = is_flipped;
  map_fn.segs = cm.segs;
  return map_fn;
}

function sai2_bezier_pt(x1, y1, cx1, cy1, cx2, cy2, x2, y2, t) {
  var u = 1 - t;
  return {
    x: u * u * u * x1 + 3 * u * u * t * cx1 + 3 * u * t * t * cx2 + t * t * t * x2,
    y: u * u * u * y1 + 3 * u * u * t * cy1 + 3 * u * t * t * cy2 + t * t * t * y2
  };
}

// Invert x(t) = 3t^2 - 2t^3 on [0, 1] to find the Bezier parameter matching a visible screen x
function sai2_solve_bezier_t(frac) {
  var f = Math.max(0, Math.min(1, frac));
  var lo = 0;
  var hi = 1;
  for (var iter = 0; iter < 8; iter++) {
    var mid = (lo + hi) * 0.5;
    if (mid * mid * (3 - 2 * mid) < f) {
      lo = mid;
    }
    else {
      hi = mid;
    }
  }
  return (lo + hi) * 0.5;
}

function sai2_boxes_overlap(box_a, box_b) {
  return !(box_a.x2 < box_b.x1 || box_a.x1 > box_b.x2 || box_a.y2 < box_b.y1 || box_a.y1 > box_b.y2);
}

// Greedy interval layering so overlapping arcs stack cleanly in 3 visual tiers (computed once at init)
function assign_sai2_tiers(junctions) {
  var sorted = junctions.slice().sort(function(a, b) {
    var ua = a.unmeasured ? 0 : 1;
    var ub = b.unmeasured ? 0 : 1;
    if (ua !== ub) {
      return ua - ub;
    }
    return Math.abs(a.d - a.a) - Math.abs(b.d - b.a);
  });

  var placed = [];
  for (var i = 0; i < sorted.length; i++) {
    var jxn = sorted[i];
    if (jxn.unmeasured) {
      jxn._tier = 0;
      continue;
    }
    var lo = Math.min(jxn.d, jxn.a);
    var hi = Math.max(jxn.d, jxn.a);
    var level = 0;
    for (var p = 0; p < placed.length; p++) {
      if (!(hi <= placed[p].lo + 5 || lo >= placed[p].hi - 5)) {
        level = Math.max(level, placed[p].lvl + 1);
      }
    }
    jxn._tier = Math.min(2, level);
    placed.push({ lo: lo, hi: hi, lvl: jxn._tier });
  }
  return sorted;
}

function sai2_pill_metrics(text_str) {
  var half_w = Math.max(
    SAI2_PILL_MIN_HALF_W,
    Math.round(text_str.length * SAI2_PILL_CHAR_HALF_W + SAI2_PILL_HALF_PAD)
  );
  return {
    halfW: half_w,
    rectW: half_w * 2 - 2
  };
}

function sai2_format_signed_delta(delta_num) {
  var rounded = Math.round(delta_num * 100) / 100;
  if (rounded === 0) {
    return '0.00';
  }
  return (rounded > 0 ? '+' : '') + rounded.toFixed(2);
}

function build_sai2_arc_pill(score_val, eff_delta, is_alt, is_complete_loss, arc_col, vis_w) {
  var score_str = score_val.toFixed(2);
  var pill_bg = is_complete_loss ? SAI2_LOST_BG : SAI2_PILL_BG;
  var primary_col = is_complete_loss ? SAI2_LOST_TXT_COL : arc_col;
  var pill_border = is_complete_loss
    ? (' stroke="' + SAI2_LOST_COL + '" stroke-width="0.7" stroke-opacity="0.7" shape-rendering="crispEdges"')
    : '';

  var has_delta = is_alt && typeof eff_delta === 'number' && !isNaN(eff_delta);
  var is_changed = has_delta && Math.abs(eff_delta) > 0.01;
  var min_vis_w = (is_changed || is_complete_loss) ? SAI2_PILL_MIN_VIS_W_ALT : SAI2_PILL_MIN_VIS_W_REF;
  if (vis_w < min_vis_w) {
    return null;
  }

  var rounded_d = has_delta ? (Math.round(eff_delta * 100) / 100) : 0;
  if (has_delta && (rounded_d !== 0 || is_complete_loss)) {
    var delta_part = ' (' + sai2_format_signed_delta(eff_delta) + ')';
    var dual_plain = score_str + delta_part;
    var dual_m = sai2_pill_metrics(dual_plain);
    if (vis_w >= dual_m.rectW + SAI2_PILL_DUAL_CLEARANCE) {
      var dual_html = is_complete_loss
        ? sai2_esc_html(dual_plain)
        : ('<tspan fill="' + primary_col + '">' + sai2_esc_html(score_str) + '</tspan><tspan fill="' + SAI2_LOST_TXT_COL + '">' + sai2_esc_html(delta_part) + '</tspan>');
      return {
        pillHtml: dual_html,
        pillBg: pill_bg,
        col: primary_col,
        borderAttr: pill_border,
        halfW: dual_m.halfW,
        rectW: dual_m.rectW
      };
    }
  }

  var single_m = sai2_pill_metrics(score_str);
  if (vis_w < Math.max(min_vis_w, single_m.rectW + SAI2_PILL_FIT_MARGIN)) {
    return null;
  }
  return {
    pillHtml: sai2_esc_html(score_str),
    pillBg: pill_bg,
    col: primary_col,
    borderAttr: pill_border,
    halfW: single_m.halfW,
    rectW: single_m.rectW
  };
}

function render_spliceai2_sashimi() {
  if (!sai2_state) {
    return;
  }
  var data = sai2_state.data;
  var all_exons = data.exons || [];
  var g_min = sai2_state.view_min;
  var g_max = sai2_state.view_max;
  var span_bp = Math.max(1, Math.round(g_max - g_min));
  var span_txt = span_bp < 1000 ? (span_bp + ' bp') : ((span_bp / 1000).toFixed(1) + ' kb');
  var coord_txt = data.chrom + ':' + Math.round(g_min).toLocaleString() + '\u2013' + Math.round(g_max).toLocaleString();

  var vis_nums = [];
  for (var i = 0; i < all_exons.length; i++) {
    var ex_item = all_exons[i];
    if (!ex_item.pseudo && ex_item.end >= g_min && ex_item.start <= g_max) {
      vis_nums.push(ex_item.num);
    }
  }
  var win_info = document.getElementById('sai2_window_info');
  if (win_info) {
    if (vis_nums.length) {
      win_info.textContent = 'Exons ' + Math.min.apply(null, vis_nums) + '\u2013' + Math.max.apply(null, vis_nums) + ' (' + coord_txt + ', ' + span_txt + ')';
    }
    else {
      win_info.textContent = coord_txt + ' (' + span_txt + ')';
    }
  }

  var is_compressed = is_sai2_compressed();
  var svg = document.getElementById('sai2_svg');
  var x_left = SAI2_X_LEFT;
  var x_right = SAI2_X_RIGHT;
  var x_of = build_spliceai2_scale(sai2_state, g_min, g_max, x_left, x_right, is_compressed);
  var svg_parts = [];

  // clip all scrolling track content cleanly to the plot area so off-screen arcs never glue to borders
  svg_parts.push('<defs><clipPath id="sai2_plot_clip"><rect x="' + x_left + '" y="' + SAI2_CLIP_Y + '" width="' + SAI2_PLOT_W + '" height="' + SAI2_CLIP_H + '"/></clipPath></defs>');

  // vertical dashed variant cursor across all tracks
  if (data.pos >= g_min && data.pos <= g_max) {
    var var_x = x_of(data.pos);
    svg_parts.push('<g clip-path="url(#sai2_plot_clip)"><line x1="' + var_x.toFixed(1) + '" y1="' + SAI2_VAR_LINE_Y1 + '" x2="' + var_x.toFixed(1) + '" y2="' + SAI2_VAR_LINE_Y2 + '" stroke="' + SAI2_GAIN_COL + '" stroke-width="1" stroke-dasharray="3,3" stroke-opacity="0.65"/></g>');
    var raw_cname = String(data.cName || '');
    var is_trunc_cname = raw_cname.length > 36;
    var disp_cname = is_trunc_cname ? (raw_cname.slice(0, 35) + '...') : raw_cname;
    var est_half_w = Math.max(26, disp_cname.length * 3.0);
    var label_x = Math.max(x_left + est_half_w, Math.min(x_right - SAI2_HEADER_RIGHT_RESERVE - est_half_w, var_x));
    var cname_title = is_trunc_cname ? ('<title>' + sai2_esc_html(raw_cname) + '</title>') : '';
    svg_parts.push('<text x="' + label_x.toFixed(1) + '" y="' + SAI2_HEADER_Y + '" text-anchor="middle" font-family="Arial,sans-serif" font-size="9.5" fill="#991b1b">' + cname_title + sai2_esc_html(disp_cname) + '</text>');
  }

  var orient_txt = x_of.flipped
    ? "5' \u2192 3' (\u2212 strand reversed)"
    : (data.strand === '-' ? 'GRCh38 (+) (\u2212 strand gene)' : 'GRCh38 (+ strand)');
  svg_parts.push('<text x="' + x_right + '" y="' + SAI2_HEADER_Y + '" text-anchor="end" font-family="Arial,sans-serif" font-size="10.5" fill="#666666">' + sai2_esc_html(orient_txt) + '</text>');

  var EXON_H = SAI2_EXON_H;
  var EXT_RED = SAI2_GAIN_COL;

  function draw_track(y_base, lane_h, is_alt) {
    var y_top = y_base - lane_h;
    var base_col = is_alt ? SAI2_MUT_COL : SAI2_WT_COL;
    var track_title = is_alt ? 'Mutant (ALT)' : 'Wild-Type (REF)';
    var title_y = y_top - SAI2_TRACK_TITLE_OFFSET;

    // place compact track title and axes outside the clip region
    svg_parts.push('<text x="' + x_left + '" y="' + title_y + '" font-family="Arial,sans-serif" font-size="10" font-weight="700" fill="' + base_col + '">' + track_title + '</text>');
    if (!is_alt) {
      svg_parts.push('<text x="' + x_right + '" y="' + title_y + '" text-anchor="end" font-family="Arial,sans-serif" font-size="9" fill="' + SAI2_LOST_COL + '">Predicted junction usage (0-1)</text>');
    }
    if (is_alt) {
      var leg_y = title_y;
      var leg_ly = leg_y - 3;
      var leg_items = [
        { x: 162, col: SAI2_GAIN_COL, dash: '', lbl: 'Gain' },
        { x: 214, col: SAI2_ALT_GAIN_COL, dash: '', lbl: 'Alt gain' },
        { x: 280, col: SAI2_MUT_COL, dash: '', lbl: 'Canonical' },
        { x: 354, col: SAI2_LOST_COL, dash: ' stroke-dasharray="4,2"', lbl: 'Lost' },
        { x: 402, col: SAI2_UNM_COL, dash: ' stroke-dasharray="3,2"', lbl: 'Unscored' }
      ];
      for (var lg = 0; lg < leg_items.length; lg++) {
        var li_it = leg_items[lg];
        svg_parts.push('<line x1="' + li_it.x + '" y1="' + leg_ly + '" x2="' + (li_it.x + 14) + '" y2="' + leg_ly + '" stroke="' + li_it.col + '" stroke-width="1.8"' + li_it.dash + '/>');
        svg_parts.push('<text x="' + (li_it.x + 17) + '" y="' + leg_y + '" font-family="Arial,sans-serif" font-size="8.5" fill="' + SAI2_LOST_TXT_COL + '">' + li_it.lbl + '</text>');
      }
    }
    svg_parts.push('<line x1="' + x_left + '" y1="' + y_top + '" x2="' + x_left + '" y2="' + y_base + '" stroke="#cccccc" stroke-width="1" shape-rendering="crispEdges"/>');
    svg_parts.push('<line x1="' + x_left + '" y1="' + y_base + '" x2="' + x_right + '" y2="' + y_base + '" stroke="#bbbbbb" stroke-width="1" shape-rendering="crispEdges"/>');

    var exon_boxes = [];
    var ext_boxes = [];

    svg_parts.push('<g clip-path="url(#sai2_plot_clip)">');

    // compute unclamped boxes for ALL exons so off-screen arc anchors retain exact corner y-positions
    for (var ei = 0; ei < all_exons.length; ei++) {
      var exon = all_exons[ei];
      var raw_x1 = x_of(exon.start);
      var raw_x2 = x_of(exon.end);
      var px_left = Math.min(raw_x1, raw_x2);
      var px_right = Math.max(raw_x1, raw_x2);
      if (px_right - px_left < 4) {
        var ex_mid = (px_left + px_right) * 0.5;
        px_left = ex_mid - 2;
        px_right = ex_mid + 2;
      }
      var is_vis_ex = (px_right >= x_left - 2 && px_left <= x_right + 2);

      if (exon.pseudo) {
        if (!is_alt && (exon.wt || 0) < 0.05) {
          continue;
        }
        var pseudo_score = is_alt ? (exon.alt || 0) : (exon.wt || 0);
        var pseudo_h = Math.max(0.28, Math.min(1.0, pseudo_score)) * EXON_H;
        var y_pseudo_top = y_base - pseudo_h;
        if (is_vis_ex) {
          var pseudo_col = is_alt ? EXT_RED : SAI2_WT_COL;
          var pe_bp = (typeof exon.bp === 'number' && exon.bp > 0) ? exon.bp : (exon.end - exon.start + 1);
          var pseudo_tip = sai2_esc_html(
            'Cryptic exon: ' + data.chrom + ':' + exon.start.toLocaleString() + '\u2013' + exon.end.toLocaleString()
            + ' (+' + pe_bp + ' bp, from ' + (exon.wt || 0).toFixed(2) + ' to ' + (exon.alt || 0).toFixed(2) + ')'
          );
          var pseudo_oid = sai2_esc_html(exon.oid || '');
          svg_parts.push('<g class="sai2-arc-grp sai2-interactive" data-oids="' + pseudo_oid + '" data-tip="' + pseudo_tip + '">');
          svg_parts.push('<rect x="' + px_left.toFixed(2) + '" y="' + y_pseudo_top.toFixed(2) + '" width="' + (px_right - px_left).toFixed(2) + '" height="' + pseudo_h.toFixed(2) + '" fill="' + pseudo_col + '" fill-opacity="' + (is_alt ? '0.24' : '0.15') + '" stroke="' + pseudo_col + '" stroke-width="1.3" stroke-dasharray="3,2"/>');
          svg_parts.push('</g>');
        }
        exon_boxes.push({ gStart: exon.start, gEnd: exon.end, pxL: px_left, pxR: px_right, yTop: y_pseudo_top });
        continue;
      }

      // canonical RefSeq exon: full height in WT, junction-scaled in ALT only when skipped/lost
      var ex_scale = (is_alt && exon.altScale !== undefined) ? exon.altScale : 1.0;
      var ex_height = ex_scale * EXON_H;
      var y_rect_top = y_base - ex_height;
      if (is_vis_ex) {
        var skip_attr = (is_alt && exon.skippedBy && exon.skippedBy.length) ? (' data-skipped-by="' + sai2_esc_html(exon.skippedBy.join(',')) + '"') : '';
        var ex_oids = get_sai2_exon_oids(exon);
        var ex_oids_attr = ex_oids.length ? (' data-oids="' + sai2_esc_html(ex_oids.join(',')) + '"') : '';
        var ex_len = exon.end - exon.start + 1;
        var ex_tip = 'Exon ' + exon.num + ' (' + data.chrom + ':' + exon.start.toLocaleString() + '-' + exon.end.toLocaleString() + ', ' + ex_len + ' bp)';
        if (is_alt && typeof exon.altScale === 'number' && exon.altScale < 1.0) {
          ex_tip += ' - reduced ALT height (estimated linear retention from TSV junction scores, not RNA-seq coverage)';
        }
        svg_parts.push('<rect class="sai2-canon-exon sai2-interactive" x="' + px_left.toFixed(2) + '" y="' + y_rect_top.toFixed(2) + '" width="' + (px_right - px_left).toFixed(2) + '" height="' + ex_height.toFixed(2) + '" fill="' + base_col + '" fill-opacity="0.80" stroke="' + base_col + '" stroke-opacity="0" stroke-width="1.2"' + skip_attr + ex_oids_attr + ' data-tip="' + sai2_esc_html(ex_tip) + '"/>');
      }
      exon_boxes.push({ gStart: exon.start, gEnd: exon.end, pxL: px_left, pxR: px_right, yTop: y_rect_top });

      // light-red dashed exon extensions sorted widest-first so narrower extensions stay clickable on top
      if (is_alt && exon.exts && exon.exts.length) {
        var sorted_exts = exon.exts.slice().sort(function(a, b) {
          return (b.bp || 0) - (a.bp || 0);
        });
        for (var xi = 0; xi < sorted_exts.length; xi++) {
          var ext = sorted_exts[xi];
          var g_ext_start = (ext.start === exon.end + 1) ? exon.end : ext.start;
          var g_ext_end = (ext.end === exon.start - 1) ? exon.start : ext.end;
          var er1 = x_of(g_ext_start);
          var er2 = x_of(g_ext_end);
          var ext_left = Math.min(er1, er2);
          var ext_right = Math.max(er1, er2);
          if (ext_right - ext_left < 3) {
            var ext_mid = (ext_left + ext_right) * 0.5;
            ext_left = ext_mid - 1.5;
            ext_right = ext_mid + 1.5;
          }
          var ext_h = Math.min(ex_height, Math.max(0.28, Math.min(1.0, ext.score || 0)) * EXON_H);
          var y_ext_top = y_base - ext_h;
          if (ext_right >= x_left - 2 && ext_left <= x_right + 2) {
            var ext_tip = sai2_esc_html(
              'Exon ' + exon.num + ' extension (+' + ext.bp + ' bp): ' + data.chrom + ':' + ext.start.toLocaleString()
              + '\u2013' + ext.end.toLocaleString() + ' (MT ' + (ext.score || 0).toFixed(2) + ')'
            );
            svg_parts.push('<g class="sai2-arc-grp sai2-interactive" data-oids="' + sai2_esc_html(ext.oid || '') + '" data-tip="' + ext_tip + '">');
            svg_parts.push('<rect x="' + ext_left.toFixed(2) + '" y="' + y_ext_top.toFixed(2) + '" width="' + (ext_right - ext_left).toFixed(2) + '" height="' + ext_h.toFixed(2) + '" fill="' + EXT_RED + '" fill-opacity="0.22" stroke="' + EXT_RED + '" stroke-width="1.3" stroke-dasharray="3,2"/>');
            svg_parts.push('</g>');
          }
          ext_boxes.push({ gStart: ext.start, gEnd: ext.end, pxL: ext_left, pxR: ext_right, yTop: y_ext_top, oid: ext.oid || '' });
        }
      }

      // qualitative truncation overlay (visible only when that truncation outcome is selected or hovered)
      if (is_alt && exon.truncs && exon.truncs.length) {
        for (var ti = 0; ti < exon.truncs.length; ti++) {
          var tr = exon.truncs[ti];
          var tr1 = x_of(tr.start);
          var tr2 = x_of(tr.end);
          var t_left = Math.max(px_left, Math.min(tr1, tr2));
          var t_right = Math.min(px_right, Math.max(tr1, tr2));
          if (t_right - t_left < 2 || t_right < x_left - 2 || t_left > x_right + 2) {
            continue;
          }
          var tr_tip = sai2_esc_html(
            'Exon ' + exon.num + ' truncation (' + tr.bp + ' bp): ' + data.chrom + ':' + tr.start.toLocaleString() + '\u2013' + tr.end.toLocaleString()
          );
          svg_parts.push('<g class="sai2-only-active sai2-interactive" style="display:none;" data-oids="' + sai2_esc_html(tr.oid || '') + '" data-tip="' + tr_tip + '">');
          svg_parts.push('<rect x="' + t_left.toFixed(2) + '" y="' + y_rect_top.toFixed(2) + '" width="' + (t_right - t_left).toFixed(2) + '" height="' + ex_height.toFixed(2) + '" fill="' + SAI2_PILL_BG + '" fill-opacity="0.72" stroke="' + SAI2_ALT_GAIN_COL + '" stroke-width="1.1" stroke-dasharray="3,2"/>');
          svg_parts.push('</g>');
        }
      }
    }

    // snap splice junction endpoints flush to the upper corners of exon/extension rectangles (unclamped)
    function resolve_corner_anchor(g_pos, sw_num, j_oid) {
      var raw_x = x_of(g_pos);
      function snap_box(box) {
        var box_w = Math.max(1, box.pxR - box.pxL);
        var inset = Math.min(sw_num * 0.5, box_w * 0.5);
        var is_g_end = Math.abs(g_pos - box.gEnd) <= Math.abs(g_pos - box.gStart);
        var use_right = x_of.flipped ? !is_g_end : is_g_end;
        return { x: use_right ? (box.pxR - inset) : (box.pxL + inset), y: box.yTop };
      }
      // 1) prefer extension box owned by this exact outcome ID (supports merged comma-joined oids, distance <= 1 bp)
      if (j_oid) {
        for (var a = 0; a < ext_boxes.length; a++) {
          if (ext_boxes[a].oid && ext_boxes[a].oid.split(',').indexOf(j_oid) !== -1 && (Math.abs(g_pos - ext_boxes[a].gStart) <= 1 || Math.abs(g_pos - ext_boxes[a].gEnd) <= 1)) {
            return snap_box(ext_boxes[a]);
          }
        }
      }
      // 2) canonical or pseudo-exon boundary (STAR intron anchor is always 1 bp outside exon edge)
      for (var b = 0; b < exon_boxes.length; b++) {
        if (Math.abs(g_pos - exon_boxes[b].gStart) <= 1 || Math.abs(g_pos - exon_boxes[b].gEnd) <= 1) {
          return snap_box(exon_boxes[b]);
        }
      }
      // 3) any other extension boundary within 1 bp
      for (var c = 0; c < ext_boxes.length; c++) {
        if (Math.abs(g_pos - ext_boxes[c].gStart) <= 1 || Math.abs(g_pos - ext_boxes[c].gEnd) <= 1) {
          return snap_box(ext_boxes[c]);
        }
      }
      // 4) intra-exonic cryptic site sits on top edge of its host exon
      for (var d = 0; d < exon_boxes.length; d++) {
        if (g_pos > exon_boxes[d].gStart && g_pos < exon_boxes[d].gEnd) {
          return { x: raw_x, y: exon_boxes[d].yTop };
        }
      }
      return { x: raw_x, y: y_base };
    }

    var min_delta = (typeof data.minDelta === 'number' && data.minDelta > 0) ? data.minDelta : 0.10;
    var jxns = is_alt ? sai2_state.alt_jxns : sai2_state.ref_jxns;
    var placed_boxes = [];
    var label_candidates = [];
    var label_queue = [];

    for (var k = 0; k < jxns.length; k++) {
      var jxn = jxns[k];
      var lo = Math.min(jxn.d, jxn.a);
      var hi = Math.max(jxn.d, jxn.a);
      if (hi < g_min || lo > g_max) {
        continue;
      }
      var is_unm = Boolean(jxn.unmeasured);
      var is_ghost = Boolean(jxn.lostGhost);
      var score_val = is_unm ? 0.10 : (jxn.score || 0);
      var has_num_delta = typeof jxn.delta === 'number' && !isNaN(jxn.delta);
      var is_loss_jxn = is_alt && !is_unm && has_num_delta && jxn.delta <= -min_delta;
      var is_complete_loss = is_alt && !is_unm && (
        is_ghost ||
        (is_loss_jxn && (score_val < 0.03 || (score_val <= 0.05 && (jxn.ref || 0) >= 0.50)))
      );
      var sw_num = is_unm ? 1.15 : (is_complete_loss ? 1.8 : (1.3 + 2.6 * Math.pow(Math.max(0.05, score_val), 2.1)));
      var sw_str = sw_num.toFixed(2);
      var anc_d = resolve_corner_anchor(jxn.d, sw_num, jxn.oid);
      var anc_a = resolve_corner_anchor(jxn.a, sw_num, jxn.oid);
      var p_left = anc_d.x <= anc_a.x ? anc_d : anc_a;
      var p_right = anc_d.x <= anc_a.x ? anc_a : anc_d;
      var px1 = p_left.x;
      var y1 = p_left.y;
      var px2 = p_right.x;
      var y2 = p_right.y;
      if (px2 - px1 < 4 || px2 < x_left || px1 > x_right) {
        continue;
      }

      // cubic Bezier control y solved so midpoint B(0.5) hits apex_y exactly: cy = (apex_y - 0.125*(y1+y2)) / 0.75
      var tier = jxn._tier || 0;
      var tier_heights = [lane_h * 0.56, lane_h * 0.72, lane_h * 0.86];
      var apex_y;
      if (is_unm) {
        apex_y = Math.min(Math.min(y1, y2) - 11, y_base - lane_h * 0.46);
      }
      else {
        apex_y = Math.min(Math.min(y1, y2) - (14 + tier * 13), y_base - tier_heights[tier]);
      }
      apex_y = Math.max(y_top + 4, apex_y);
      var cy = (apex_y - 0.125 * (y1 + y2)) / 0.75;
      var col = is_unm ? SAI2_UNM_COL : (is_complete_loss ? SAI2_LOST_COL : (is_alt ? (jxn.col || base_col) : base_col));

      var delta_txt;
      var est_d = (is_alt && !has_num_delta && typeof jxn.ref === 'number' && !isNaN(jxn.ref)) ? (score_val - jxn.ref) : null;
      if (is_unm) {
        delta_txt = ' - Not in Top-3 \u0394 (unscored in TSV)';
      }
      else if (is_alt && has_num_delta) {
        var ref_txt = (typeof jxn.ref === 'number' && !isNaN(jxn.ref)) ? jxn.ref.toFixed(2) : '0.00';
        delta_txt = ' (' + (is_complete_loss ? 'Lost, ' : '') + '\u0394 ' + (jxn.delta >= 0 ? '+' : '') + jxn.delta.toFixed(2) + ', from ' + ref_txt + ' to ' + score_val.toFixed(2) + ')';
      }
      else if (is_alt && is_complete_loss) {
        delta_txt = est_d !== null
          ? (' (Lost, from ' + jxn.ref.toFixed(2) + ' to ' + score_val.toFixed(2) + ')')
          : (' (Lost, ALT ' + score_val.toFixed(2) + ')');
      }
      else if (is_alt) {
        delta_txt = ' (ALT ' + score_val.toFixed(2) + ')';
      }
      else {
        delta_txt = ' (WT ' + score_val.toFixed(2) + ')';
      }
      var tip = sai2_esc_html(jxn.desc + ': ' + data.chrom + ':' + jxn.d.toLocaleString() + ' \u2192 ' + jxn.a.toLocaleString() + delta_txt);
      var oid_attr = sai2_esc_html(jxn.oid || '');
      var path_d = 'M ' + px1.toFixed(2) + ',' + y1.toFixed(2) + ' C ' + px1.toFixed(2) + ',' + cy.toFixed(2) + ' ' + px2.toFixed(2) + ',' + cy.toFixed(2) + ' ' + px2.toFixed(2) + ',' + y2.toFixed(2);
      var grp_cls = 'sai2-arc-grp sai2-interactive';
      var dash_attr = is_unm ? ' stroke-dasharray="3,3"' : (is_complete_loss ? ' stroke-dasharray="5,3"' : '');
      var op_attr = is_unm ? ' stroke-opacity="0.72"' : (is_complete_loss ? ' stroke-opacity="0.82"' : '');

      svg_parts.push('<g class="' + grp_cls + '" data-oids="' + oid_attr + '" data-tip="' + tip + '">');
      svg_parts.push('<path d="' + path_d + '" fill="none" stroke="transparent" stroke-width="10"/>');
      svg_parts.push('<path d="' + path_d + '" fill="none" stroke="' + col + '" stroke-width="' + sw_str + '"' + dash_attr + op_attr + '/>');
      svg_parts.push('</g>');

      // never print numeric score badges on unmeasured RefSeq context arcs
      if (is_unm) {
        continue;
      }
      var vis_w = Math.min(x_right, px2) - Math.max(x_left, px1);
      var eff_delta = is_alt ? (has_num_delta ? jxn.delta : est_d) : null;
      var pill_spec = build_sai2_arc_pill(score_val, eff_delta, is_alt, is_complete_loss, col, vis_w);
      if (!pill_spec) {
        continue;
      }

      label_candidates.push({
        priority: (is_alt && eff_delta !== null && eff_delta > 0) ? 1 : 2,
        px1: px1, y1: y1, px2: px2, y2: y2, cy: cy,
        tPref: jxn.tPref || 0.50,
        pillHtml: pill_spec.pillHtml,
        pillBg: pill_spec.pillBg,
        col: pill_spec.col,
        halfW: pill_spec.halfW,
        rectW: pill_spec.rectW,
        borderAttr: pill_spec.borderAttr,
        oid: oid_attr,
        tip: tip
      });
    }

    svg_parts.push('</g>');

    // 2-pass pill placement outside clipPath: Pass 1 = gains (delta > 0), Pass 2 = losses & canonicals
    for (var pass = 1; pass <= 2; pass++) {
      for (var ci = 0; ci < label_candidates.length; ci++) {
        var cand = label_candidates[ci];
        if (cand.priority !== pass) {
          continue;
        }
        var edge_pad = cand.halfW + 2;
        var t_cands = [cand.tPref, 0.50, 0.35, 0.65, 0.26, 0.74];
        if (cand.px1 < x_left + edge_pad || cand.px2 > x_right - edge_pad) {
          var arc_w = cand.px2 - cand.px1;
          var t_lo = sai2_solve_bezier_t((Math.max(cand.px1, x_left + edge_pad) - cand.px1) / arc_w);
          var t_hi = sai2_solve_bezier_t((Math.min(cand.px2, x_right - edge_pad) - cand.px1) / arc_w);
          if (t_hi > t_lo) {
            t_cands.push((t_lo + t_hi) * 0.5, t_lo + (t_hi - t_lo) * 0.35, t_lo + (t_hi - t_lo) * 0.65);
          }
        }

        var chosen = null;
        for (var tc = 0; tc < t_cands.length; tc++) {
          var pt = sai2_bezier_pt(cand.px1, cand.y1, cand.px1, cand.cy, cand.px2, cand.cy, cand.px2, cand.y2, t_cands[tc]);
          if (pt.x < x_left + edge_pad || pt.x > x_right - edge_pad || pt.y < y_top + SAI2_PILL_TOP_PAD || pt.y > y_base - SAI2_PILL_BOT_PAD) {
            continue;
          }
          var box = {
            x1: pt.x - cand.halfW,
            y1: pt.y - SAI2_PILL_COLLIDE_HALF_H,
            x2: pt.x + cand.halfW,
            y2: pt.y + SAI2_PILL_COLLIDE_HALF_H,
            cx: pt.x,
            cy: pt.y
          };
          var overlaps = false;
          for (var pb = 0; pb < placed_boxes.length; pb++) {
            if (sai2_boxes_overlap(box, placed_boxes[pb])) {
              overlaps = true;
              break;
            }
          }
          if (!overlaps) {
            chosen = box;
            break;
          }
        }
        if (chosen) {
          placed_boxes.push(chosen);
          label_queue.push({
            box: chosen,
            col: cand.col,
            pillBg: cand.pillBg,
            html: cand.pillHtml,
            rectW: cand.rectW,
            borderAttr: cand.borderAttr,
            oid: cand.oid,
            tip: cand.tip
          });
        }
      }
    }

    for (var li = 0; li < label_queue.length; li++) {
      var lbl = label_queue[li];
      var box_l = lbl.box;
      svg_parts.push('<g class="sai2-arc-grp sai2-interactive" data-oids="' + lbl.oid + '" data-tip="' + lbl.tip + '">');
      svg_parts.push('<rect x="' + (box_l.cx - lbl.rectW * 0.5).toFixed(1) + '" y="' + (box_l.cy - SAI2_PILL_H * 0.5).toFixed(1) + '" width="' + lbl.rectW + '" height="' + SAI2_PILL_H + '" rx="' + SAI2_PILL_RX + '" fill="' + lbl.pillBg + '" fill-opacity="0.96"' + lbl.borderAttr + '/>');
      svg_parts.push('<text x="' + box_l.cx.toFixed(1) + '" y="' + (box_l.cy + SAI2_PILL_TEXT_DY).toFixed(1) + '" text-anchor="middle" font-family="Arial,sans-serif" font-size="' + SAI2_PILL_FONT_SIZE + '" font-weight="700" fill="' + lbl.col + '">' + lbl.html + '</text>');
      svg_parts.push('</g>');
    }
  }

  // Row 1: Wild-Type (REF), Row 2: Mutant (ALT) (consistent with SpliceAI-visual v1)
  draw_track(SAI2_WT_Y_BASE, SAI2_WT_LANE_H, false);
  draw_track(SAI2_MUT_Y_BASE, SAI2_MUT_LANE_H, true);

  // Row 3: 1D Sites (ALT) track: strict 0.0-1.0 Y-axis for real TSV 1D scores only
  var s_base = SAI2_1D_Y_BASE;
  var s_height = SAI2_1D_H;
  var s_top = SAI2_1D_Y_TOP;
  var s_hdr_y = SAI2_1D_HDR_Y;
  svg_parts.push('<line x1="' + x_left + '" y1="' + s_top + '" x2="' + x_left + '" y2="' + s_base + '" stroke="#333333" stroke-width="1" shape-rendering="crispEdges"/>');
  svg_parts.push('<line x1="' + x_left + '" y1="' + s_base + '" x2="' + x_right + '" y2="' + s_base + '" stroke="#bbbbbb" stroke-width="1" shape-rendering="crispEdges"/>');
  var ticks_1d = [0.0, 0.5, 1.0];
  for (var tk = 0; tk < ticks_1d.length; tk++) {
    var tick_y = s_base - ticks_1d[tk] * s_height;
    svg_parts.push('<line x1="' + (x_left - 4) + '" y1="' + tick_y.toFixed(1) + '" x2="' + x_left + '" y2="' + tick_y.toFixed(1) + '" stroke="#333333" stroke-width="1"/>');
    svg_parts.push('<text x="' + (x_left - 7) + '" y="' + (tick_y + 3.5).toFixed(1) + '" text-anchor="end" font-family="Arial,sans-serif" font-size="10" fill="#444444">' + ticks_1d[tk].toFixed(1) + '</text>');
  }
  // place compact 1D track title and legend strictly above y=1.0 so vertical bars never cut through labels
  svg_parts.push('<text x="' + x_left + '" y="' + s_hdr_y + '" font-family="Arial,sans-serif" font-size="10" font-weight="700" fill="#333333">1D Sites (ALT)</text>');
  svg_parts.push('<line x1="' + (x_right - 188) + '" y1="' + (s_hdr_y - 3.5) + '" x2="' + (x_right - 176) + '" y2="' + (s_hdr_y - 3.5) + '" stroke="#15803d" stroke-width="2"/><text x="' + (x_right - 172) + '" y="' + s_hdr_y + '" font-family="Arial,sans-serif" font-size="9.5" fill="#333333">Donor</text>');
  svg_parts.push('<line x1="' + (x_right - 128) + '" y1="' + (s_hdr_y - 3.5) + '" x2="' + (x_right - 116) + '" y2="' + (s_hdr_y - 3.5) + '" stroke="#b91c1c" stroke-width="2"/><text x="' + (x_right - 112) + '" y="' + s_hdr_y + '" font-family="Arial,sans-serif" font-size="9.5" fill="#333333">Acceptor</text>');
  svg_parts.push('<line x1="' + (x_right - 54) + '" y1="' + (s_hdr_y - 3.5) + '" x2="' + (x_right - 42) + '" y2="' + (s_hdr_y - 3.5) + '" stroke="#555555" stroke-width="1.6" stroke-dasharray="2.5,2"/><text x="' + (x_right - 38) + '" y="' + s_hdr_y + '" font-family="Arial,sans-serif" font-size="9.5" fill="#555555">WT</text>');

  svg_parts.push('<g clip-path="url(#sai2_plot_clip)">');
  var sites_1d = data.sites1D || [];
  for (var si = 0; si < sites_1d.length; si++) {
    var site = sites_1d[si];
    if (site.pos < g_min || site.pos > g_max) {
      continue;
    }
    var sx = x_of(site.pos);
    var oids_attr = sai2_esc_html((site.oids || []).join(','));
    if (site.unmeasured) {
      // unscored canonical RefSeq boundary: tiny neutral tick below 0.0 (never a fake score bar)
      var unm_name = site.type === 'don' ? "Canonical 5'ss" : "Canonical 3'ss";
      var unm_tip = sai2_esc_html(unm_name + ' (Exon ' + site.exon + ', ' + data.chrom + ':' + site.pos.toLocaleString() + ') - Not in Top-3 1D \u0394 (unscored in TSV)');
      svg_parts.push('<g class="sai2-arc-grp sai2-interactive" data-oids="' + oids_attr + '" data-tip="' + unm_tip + '">');
      svg_parts.push('<rect x="' + (sx - 5).toFixed(1) + '" y="' + (s_base - 2) + '" width="10" height="10" fill="transparent"/>');
      svg_parts.push('<line x1="' + sx.toFixed(1) + '" y1="' + s_base + '" x2="' + sx.toFixed(1) + '" y2="' + (s_base + SAI2_1D_UNM_TICK_H) + '" stroke="#94a3b8" stroke-width="1.6"/>');
      svg_parts.push('</g>');
      continue;
    }

    var site_col = site.type === 'don' ? '#15803d' : '#b91c1c';
    var site_name = site.type === 'don' ? "Donor 5'ss" : "Acceptor 3'ss";
    var delta_val = (typeof site.delta === 'number' && !isNaN(site.delta)) ? site.delta : (site.alt - site.ref);
    var site_tip = sai2_esc_html(
      '1D ' + site_name + ' (' + data.chrom + ':' + site.pos.toLocaleString() + ') - from '
      + site.ref.toFixed(2) + ' to ' + site.alt.toFixed(2) + ' (\u0394 ' + (delta_val >= 0 ? '+' : '') + delta_val.toFixed(2) + ')'
    );
    svg_parts.push('<g class="sai2-arc-grp sai2-interactive" data-oids="' + oids_attr + '" data-tip="' + site_tip + '">');
    svg_parts.push('<rect x="' + (sx - 6).toFixed(1) + '" y="' + s_top + '" width="12" height="' + (s_height + 4) + '" fill="transparent"/>');
    // hollow circle on complete loss (<0.03) or >=99.9% linear collapse of a strong site (ref>=0.50 -> alt<=0.05)
    var is_abolished = delta_val <= -0.05 && (site.alt < 0.03 || (site.alt <= 0.05 && site.ref >= 0.50));
    var has_alt_bar = !is_abolished && site.alt >= 0.03;
    if (Math.abs(delta_val) >= 0.05) {
      var wt_x = has_alt_bar ? (sx - SAI2_1D_WT_SHIFT_X) : sx;
      var wt_y = s_base - site.ref * s_height;
      svg_parts.push('<line x1="' + wt_x.toFixed(1) + '" y1="' + s_base + '" x2="' + wt_x.toFixed(1) + '" y2="' + wt_y.toFixed(1) + '" stroke="' + site_col + '" stroke-opacity="0.65" stroke-width="1.6" stroke-dasharray="2.5,2"/>');
      svg_parts.push('<line x1="' + (wt_x - 2.2).toFixed(1) + '" y1="' + wt_y.toFixed(1) + '" x2="' + (wt_x + 2.2).toFixed(1) + '" y2="' + wt_y.toFixed(1) + '" stroke="' + site_col + '" stroke-opacity="0.75" stroke-width="1.4"/>');
    }
    if (is_abolished) {
      // hollow circle at 0.0 makes complete or near-complete splice-site abolition unmistakable
      svg_parts.push('<circle cx="' + sx.toFixed(1) + '" cy="' + (s_base - SAI2_1D_ABOLISHED_CY_OFFSET).toFixed(1) + '" r="' + SAI2_1D_ABOLISHED_R + '" fill="' + SAI2_PILL_BG + '" stroke="' + site_col + '" stroke-width="1.6"/>');
    }
    else if (has_alt_bar) {
      svg_parts.push('<line x1="' + sx.toFixed(1) + '" y1="' + s_base + '" x2="' + sx.toFixed(1) + '" y2="' + (s_base - site.alt * s_height).toFixed(1) + '" stroke="' + site_col + '" stroke-width="2.2"/>');
    }
    svg_parts.push('</g>');
  }
  svg_parts.push('</g>');

  // bottom RefSeq gene model track (backbone spans all local exons so intronic zooms stay anchored)
  var gene_y = SAI2_GENE_Y;
  if (all_exons.length) {
    var exon_px = [];
    for (var gi = 0; gi < all_exons.length; gi++) {
      var g_ex = all_exons[gi];
      var gx_a = x_of(g_ex.start);
      var gx_b = x_of(g_ex.end);
      var g_l = Math.min(gx_a, gx_b);
      var g_r = Math.max(gx_a, gx_b);
      if (g_r - g_l < 6) {
        var g_mid = (g_l + g_r) * 0.5;
        g_l = g_mid - 3;
        g_r = g_mid + 3;
      }
      exon_px.push({ exon: g_ex, l: g_l, r: g_r });
    }
    exon_px.sort(function(a, b) {
      return a.l - b.l;
    });

    var gx_min = exon_px[0].l;
    var gx_max = exon_px[exon_px.length - 1].r;
    var vis_exon_count = 0;
    for (var vc = 0; vc < exon_px.length; vc++) {
      if (exon_px[vc].r >= x_left && exon_px[vc].l <= x_right) {
        vis_exon_count++;
      }
    }

    svg_parts.push('<g clip-path="url(#sai2_plot_clip)">');
    svg_parts.push('<line x1="' + gx_min.toFixed(1) + '" y1="' + gene_y + '" x2="' + gx_max.toFixed(1) + '" y2="' + gene_y + '" stroke="#1e293b" stroke-width="1.4"/>');

    var break_labels = [];
    if (is_compressed && x_of.segs) {
      for (var bi = 0; bi < x_of.segs.length; bi++) {
        var sg = x_of.segs[bi];
        if (sg.kind === 'intron_comp' && sg.bp > 900) {
          var sx1 = x_of(sg.s);
          var sx2 = x_of(sg.e);
          var seg_px_w = Math.abs(sx2 - sx1);
          var mid_x = (sx1 + sx2) * 0.5;
          if (seg_px_w >= 68 && mid_x > Math.max(x_left + 32, gx_min + 34) && mid_x < Math.min(x_right - 32, gx_max - 34)) {
            break_labels.push({ mx: mid_x, kb: (sg.bp / 1000).toFixed(1) });
          }
        }
      }
    }

    // anchor intron chevrons to each intron gap so they pan rigidly with exons
    var dir = (data.strand === '-' && !x_of.flipped) ? -1 : 1;
    for (var gap_i = 0; gap_i < exon_px.length - 1; gap_i++) {
      var gap_l = exon_px[gap_i].r;
      var gap_r = exon_px[gap_i + 1].l;
      if (gap_r < x_left || gap_l > x_right || gap_r - gap_l < 36) {
        continue;
      }
      for (var cx = gap_l + 24; cx <= gap_r - 20; cx += 46) {
        if (cx < x_left + 4 || cx > x_right - 4) {
          continue;
        }
        var near_break = false;
        for (var br = 0; br < break_labels.length; br++) {
          if (Math.abs(cx - break_labels[br].mx) < 36) {
            near_break = true;
            break;
          }
        }
        if (!near_break) {
          svg_parts.push('<polyline points="' + (cx - 3.5 * dir).toFixed(1) + ',' + (gene_y - 3) + ' ' + cx.toFixed(1) + ',' + gene_y + ' ' + (cx - 3.5 * dir).toFixed(1) + ',' + (gene_y + 3) + '" fill="none" stroke="' + SAI2_LOST_TXT_COL + '" stroke-width="1.2"/>');
        }
      }
    }

    for (var bl_i = 0; bl_i < break_labels.length; bl_i++) {
      var bl = break_labels[bl_i];
      svg_parts.push('<rect x="' + (bl.mx - 27).toFixed(1) + '" y="' + (gene_y - 7) + '" width="54" height="14" fill="' + SAI2_PILL_BG + '"/>');
      svg_parts.push('<text x="' + bl.mx.toFixed(1) + '" y="' + (gene_y + 3.5) + '" text-anchor="middle" font-family="Consolas,monospace" font-size="10" fill="#666666">// ' + bl.kb + 'kb</text>');
    }

    for (var ge = 0; ge < exon_px.length; ge++) {
      var item = exon_px[ge];
      if (item.r < x_left - 2 || item.l > x_right + 2) {
        continue;
      }
      var gw = item.r - item.l;
      if (item.exon.pseudo) {
        var pe_bot_tip = sai2_esc_html('Cryptic exon: ' + data.chrom + ':' + item.exon.start.toLocaleString() + '-' + item.exon.end.toLocaleString());
        svg_parts.push('<g class="sai2-arc-grp sai2-interactive" data-oids="' + sai2_esc_html(item.exon.oid || '') + '" data-tip="' + pe_bot_tip + '">');
        svg_parts.push('<rect x="' + item.l.toFixed(1) + '" y="' + (gene_y - SAI2_GENE_PE_H * 0.5) + '" width="' + gw.toFixed(1) + '" height="' + SAI2_GENE_PE_H + '" fill="#fff5f5" stroke="' + EXT_RED + '" stroke-width="1.4" stroke-dasharray="3,2"/>');
        svg_parts.push('</g>');
      }
      else {
        var eh = item.exon.cds ? SAI2_GENE_CDS_H : SAI2_GENE_UTR_H;
        var g_ex_oids = get_sai2_exon_oids(item.exon);
        if (g_ex_oids.length) {
          var g_ex_tip = sai2_esc_html('Exon ' + item.exon.num + ' (' + data.chrom + ':' + item.exon.start.toLocaleString() + '-' + item.exon.end.toLocaleString() + ')');
          svg_parts.push('<rect class="sai2-interactive" x="' + item.l.toFixed(1) + '" y="' + (gene_y - eh / 2).toFixed(1) + '" width="' + gw.toFixed(1) + '" height="' + eh + '" fill="#1e293b" data-oids="' + sai2_esc_html(g_ex_oids.join(',')) + '" data-tip="' + g_ex_tip + '"/>');
        }
        else {
          svg_parts.push('<rect x="' + item.l.toFixed(1) + '" y="' + (gene_y - eh / 2).toFixed(1) + '" width="' + gw.toFixed(1) + '" height="' + eh + '" fill="#1e293b"/>');
        }
      }
    }
    svg_parts.push('</g>');

    // exon text labels outside clip, guarded against edge slicing and dense-gene overlaps
    var compact_ex = vis_exon_count > 6;
    var last_lbl_x = -1e9;
    for (var le = 0; le < exon_px.length; le++) {
      var l_item = exon_px[le];
      if (l_item.r < x_left || l_item.l > x_right) {
        continue;
      }
      var vis_cx = (Math.max(x_left, l_item.l) + Math.min(x_right, l_item.r)) * 0.5;
      var min_edge_pad = l_item.exon.pseudo ? 32 : 18;
      if (vis_cx < x_left + min_edge_pad || vis_cx > x_right - min_edge_pad) {
        continue;
      }
      var min_gap = l_item.exon.pseudo ? 44 : (compact_ex ? 28 : 42);
      if (vis_cx - last_lbl_x < min_gap) {
        continue;
      }
      last_lbl_x = vis_cx;
      if (l_item.exon.pseudo) {
        var pe_lbl_tip = sai2_esc_html('Cryptic exon: ' + data.chrom + ':' + l_item.exon.start.toLocaleString() + '-' + l_item.exon.end.toLocaleString());
        svg_parts.push('<g class="sai2-arc-grp sai2-interactive" data-oids="' + sai2_esc_html(l_item.exon.oid || '') + '" data-tip="' + pe_lbl_tip + '">');
        svg_parts.push('<text x="' + vis_cx.toFixed(1) + '" y="' + SAI2_GENE_LBL_Y + '" text-anchor="middle" font-family="Arial,sans-serif" font-size="10.5" font-weight="700" fill="' + EXT_RED + '">Pseudo-exon</text>');
        svg_parts.push('</g>');
      }
      else {
        var lbl_oids = get_sai2_exon_oids(l_item.exon);
        var lbl_text = compact_ex ? ('Ex' + l_item.exon.num) : ('Exon ' + l_item.exon.num);
        if (lbl_oids.length) {
          var lbl_tip = sai2_esc_html('Exon ' + l_item.exon.num + ' (' + data.chrom + ':' + l_item.exon.start.toLocaleString() + '-' + l_item.exon.end.toLocaleString() + ')');
          svg_parts.push('<text class="sai2-interactive" x="' + vis_cx.toFixed(1) + '" y="' + SAI2_GENE_LBL_Y + '" text-anchor="middle" font-family="Arial,sans-serif" font-size="' + (compact_ex ? 10 : 11) + '" fill="#222222" data-oids="' + sai2_esc_html(lbl_oids.join(',')) + '" data-tip="' + lbl_tip + '">' + lbl_text + '</text>');
        }
        else {
          svg_parts.push('<text x="' + vis_cx.toFixed(1) + '" y="' + SAI2_GENE_LBL_Y + '" text-anchor="middle" font-family="Arial,sans-serif" font-size="' + (compact_ex ? 10 : 11) + '" fill="#222222">' + lbl_text + '</text>');
        }
      }
    }
  }

  render_sai2_seq_track(sai2_state, x_of, g_min, g_max, is_compressed, svg_parts);

  svg.innerHTML = svg_parts.join('');
  sai2_state.hover_el = null;
  apply_sai2_outcome_opacity();
  update_sai2_default_readout();
}

function sai2_compute_seq_segments(state, g_min, g_max, is_compressed) {
  var eligible = [];
  var compressed = [];
  if (!is_compressed) {
    var px_per_bp = SAI2_PLOT_W / Math.max(1e-6, g_max - g_min);
    var lo = Math.max(1, Math.ceil(g_min));
    var hi = Math.floor(g_max);
    if (px_per_bp >= SAI2_SEQ_MIN_PX_PER_BP && hi >= lo) {
      eligible.push({ s: lo, e: hi, pxPerBp: px_per_bp });
    }
    return { eligible: eligible, compressed: compressed, hasEligible: eligible.length > 0 };
  }
  var cm = state.coord_map;
  var u_min = cm.g_to_u(g_min);
  var u_max = cm.g_to_u(g_max);
  var px_per_u = SAI2_PLOT_W / Math.max(1e-6, u_max - u_min);
  var segs = cm.segs || [];
  for (var i = 0; i < segs.length; i++) {
    var seg = segs[i];
    if (seg.e < g_min || seg.s > g_max) {
      continue;
    }
    var vis_s = Math.max(g_min, seg.s);
    var vis_e = Math.min(g_max, seg.e);
    if (vis_e <= vis_s) {
      continue;
    }
    var seg_px_per_bp = px_per_u * seg.slope;
    if (seg_px_per_bp >= SAI2_SEQ_MIN_PX_PER_BP) {
      var g_lo = Math.max(1, Math.ceil(vis_s));
      var g_hi = Math.floor(vis_e);
      if (eligible.length && g_lo <= eligible[eligible.length - 1].e) {
        g_lo = eligible[eligible.length - 1].e + 1;
      }
      if (g_hi >= g_lo) {
        eligible.push({ s: g_lo, e: g_hi, pxPerBp: seg_px_per_bp });
      }
    }
    else {
      compressed.push({ s: vis_s, e: vis_e, pxPerBp: seg_px_per_bp });
    }
  }
  return { eligible: eligible, compressed: compressed, hasEligible: eligible.length > 0 };
}

function sai2_has_inflight_chunk(chunk_list, state) {
  for (var i = 0; i < chunk_list.length; i++) {
    if (state.seq_inflight[chunk_list[i]]) {
      return true;
    }
  }
  return false;
}

function sai2_has_recent_failed_chunk(chunk_list, state, now_ms) {
  for (var i = 0; i < chunk_list.length; i++) {
    var ts = state.seq_failed_chunks[chunk_list[i]];
    if (ts && (now_ms - ts) < SAI2_SEQ_RETRY_COOLDOWN_MS) {
      return true;
    }
  }
  return false;
}

function sai2_needed_seq_chunks(state, seq_layout) {
  var seen = {};
  var out = [];
  var now_ms = Date.now();
  function add_chunk(c_idx) {
    if (c_idx < 0 || seen[c_idx]) {
      return;
    }
    seen[c_idx] = true;
    if (state.seq_cache[c_idx] || state.seq_inflight[c_idx]) {
      return;
    }
    var fail_ts = state.seq_failed_chunks[c_idx];
    if (fail_ts && (now_ms - fail_ts) < SAI2_SEQ_RETRY_COOLDOWN_MS) {
      return;
    }
    out.push(c_idx);
  }
  var eligible = seq_layout.eligible || [];
  for (var i = 0; i < eligible.length; i++) {
    var c_lo = sai2_chunk_index(eligible[i].s);
    var c_hi = sai2_chunk_index(eligible[i].e);
    for (var c = c_lo; c <= c_hi; c++) {
      add_chunk(c);
    }
  }
  if (state.seq_ref_verified === null) {
    var ref_chunks = sai2_required_ref_chunks(state.data.pos, state.data.ref);
    for (var r = 0; r < ref_chunks.length; r++) {
      add_chunk(ref_chunks[r]);
    }
  }
  return out;
}

function sai2_fetch_seq_chunks(state, chunk_indices) {
  if (!state || !state.seq_url || !state.seq_chrom || state.seq_unavailable || state.seq_ref_verified === false) {
    return;
  }
  if (typeof $ === 'undefined' || !$.ajax) {
    return;
  }
  for (var i = 0; i < chunk_indices.length; i++) {
    (function(c_idx) {
      if (state.seq_cache[c_idx] || state.seq_inflight[c_idx]) {
        return;
      }
      state.seq_inflight[c_idx] = true;
      var bounds = sai2_chunk_bounds(c_idx);
      var req_epoch = state.seq_epoch;
      var req_headers = {};
      if (state.csrf_token) {
        req_headers['X-CSRFToken'] = state.csrf_token;
      }
      $.ajax({
        url: state.seq_url,
        type: 'POST',
        dataType: 'json',
        headers: req_headers,
        data: {
          chrom: state.seq_chrom,
          start: bounds.start,
          end: bounds.end
        }
      }).done(function(resp) {
        if (sai2_state !== state || state.seq_epoch !== req_epoch) {
          return;
        }
        if (resp && typeof resp.seq === 'string' && typeof resp.start === 'number' && typeof resp.end === 'number') {
          state.seq_cache[c_idx] = {
            start: resp.start,
            end: resp.end,
            seq: resp.seq.toUpperCase()
          };
          delete state.seq_failed_chunks[c_idx];
          if (state.seq_ref_verified === null) {
            var v_res = sai2_verify_ref_against_cache(state.data.pos, state.data.ref, state.seq_cache);
            if (v_res === 'ok') {
              state.seq_ref_verified = true;
            }
            else if (v_res === 'mismatch' || v_res === 'invalid_ref') {
              state.seq_ref_verified = false;
              state.seq_ref_error = v_res;
            }
          }
        }
        else {
          state.seq_failed_chunks[c_idx] = Date.now();
        }
      }).fail(function(xhr) {
        if (sai2_state !== state || state.seq_epoch !== req_epoch) {
          return;
        }
        if (xhr && xhr.status === 503) {
          state.seq_unavailable = true;
        }
        else {
          state.seq_failed_chunks[c_idx] = Date.now();
        }
      }).always(function() {
        delete state.seq_inflight[c_idx];
        if (sai2_state === state && state.seq_epoch === req_epoch) {
          schedule_sai2_render();
        }
      });
    })(chunk_indices[i]);
  }
}

function sai2_schedule_seq_fetch(state) {
  if (!state || !state.seq_url || !state.seq_chrom || state.seq_unavailable || state.seq_ref_verified === false) {
    return;
  }
  if (state.seq_fetch_timer) {
    clearTimeout(state.seq_fetch_timer);
    state.seq_fetch_timer = null;
  }
  var delay = state.dragging ? 90 : 30;
  state.seq_fetch_timer = setTimeout(function() {
    state.seq_fetch_timer = null;
    if (sai2_state !== state || state.seq_unavailable || state.seq_ref_verified === false) {
      return;
    }
    var cur_layout = sai2_compute_seq_segments(state, state.view_min, state.view_max, is_sai2_compressed());
    if (!cur_layout.hasEligible) {
      return;
    }
    var missing = sai2_needed_seq_chunks(state, cur_layout);
    if (missing.length) {
      sai2_fetch_seq_chunks(state, missing);
    }
  }, delay);
}

function render_sai2_seq_track(state, x_of, g_min, g_max, is_compressed, svg_parts) {
  var x_left = SAI2_X_LEFT;
  var x_right = SAI2_X_RIGHT;
  var x_mid = (x_left + x_right) * 0.5;
  var seq_layout = sai2_compute_seq_segments(state, g_min, g_max, is_compressed);
  var strip_lbl = x_of.flipped ? "5'\u21923' (\u2212)" : 'GRCh38 (+)';

  if (!seq_layout.hasEligible) {
    svg_parts.push('<line x1="' + x_left + '" y1="' + SAI2_SEQ_Y_TOP + '" x2="' + x_right + '" y2="' + SAI2_SEQ_Y_TOP + '" stroke="#e2e8f0" stroke-width="1" shape-rendering="crispEdges"/>');
    svg_parts.push('<line x1="' + x_left + '" y1="' + SAI2_SEQ_Y_BOT + '" x2="' + x_right + '" y2="' + SAI2_SEQ_Y_BOT + '" stroke="#e2e8f0" stroke-width="1" shape-rendering="crispEdges"/>');
    svg_parts.push('<text x="' + (x_left - 6) + '" y="' + SAI2_SEQ_TEXT_Y + '" text-anchor="end" font-family="Arial,sans-serif" font-size="9" font-weight="700" fill="#94a3b8">' + sai2_esc_html(strip_lbl) + '</text>');
    svg_parts.push('<text x="' + x_mid.toFixed(1) + '" y="' + SAI2_SEQ_TEXT_Y + '" text-anchor="middle" font-family="Arial,sans-serif" font-size="10" fill="#94a3b8">Zoom in (\u00b145 bp) to view GRCh38 nucleotide sequence</text>');
    return;
  }

  svg_parts.push('<line x1="' + x_left + '" y1="' + SAI2_SEQ_Y_TOP + '" x2="' + x_right + '" y2="' + SAI2_SEQ_Y_TOP + '" stroke="#cbd5e1" stroke-width="1" shape-rendering="crispEdges"/>');
  svg_parts.push('<line x1="' + x_left + '" y1="' + SAI2_SEQ_Y_BOT + '" x2="' + x_right + '" y2="' + SAI2_SEQ_Y_BOT + '" stroke="#cbd5e1" stroke-width="1" shape-rendering="crispEdges"/>');
  svg_parts.push('<text x="' + (x_left - 6) + '" y="' + SAI2_SEQ_TEXT_Y + '" text-anchor="end" font-family="Arial,sans-serif" font-size="9" font-weight="700" fill="#475569">' + sai2_esc_html(strip_lbl) + '</text>');

  svg_parts.push('<g clip-path="url(#sai2_plot_clip)">');

  if (state.seq_unavailable) {
    svg_parts.push('<text x="' + x_mid.toFixed(1) + '" y="' + SAI2_SEQ_TEXT_Y + '" text-anchor="middle" font-family="Arial,sans-serif" font-size="10" fill="#64748b">GRCh38 reference sequence unavailable</text>');
    svg_parts.push('</g>');
    return;
  }

  var data = state.data;
  if (state.seq_ref_verified === null) {
    var v_status = sai2_verify_ref_against_cache(data.pos, data.ref, state.seq_cache);
    if (v_status === 'ok') {
      state.seq_ref_verified = true;
    }
    else if (v_status === 'mismatch' || v_status === 'invalid_ref') {
      state.seq_ref_verified = false;
      state.seq_ref_error = v_status;
    }
  }

  if (state.seq_ref_verified === false) {
    var err_msg = state.seq_ref_error === 'invalid_ref'
      ? 'Reference allele unavailable - nucleotide track disabled'
      : 'Reference sequence mismatch at variant position - nucleotide track disabled';
    svg_parts.push('<text x="' + x_mid.toFixed(1) + '" y="' + SAI2_SEQ_TEXT_Y + '" text-anchor="middle" font-family="Arial,sans-serif" font-size="10" fill="#64748b">' + err_msg + '</text>');
    svg_parts.push('</g>');
    return;
  }

  var missing_chunks = sai2_needed_seq_chunks(state, seq_layout);
  if (missing_chunks.length) {
    sai2_schedule_seq_fetch(state);
  }

  if (state.seq_ref_verified === null) {
    var ref_chunks = sai2_required_ref_chunks(data.pos, data.ref);
    var ref_active = Boolean(state.seq_fetch_timer) || sai2_has_inflight_chunk(ref_chunks, state);
    var ref_failed = !ref_active && sai2_has_recent_failed_chunk(ref_chunks, state, Date.now());
    var wait_msg = ref_failed
      ? 'GRCh38 sequence temporarily unavailable'
      : (state.seq_url ? 'Loading GRCh38 sequence\u2026' : 'GRCh38 reference sequence unavailable');
    svg_parts.push('<text x="' + x_mid.toFixed(1) + '" y="' + SAI2_SEQ_TEXT_Y + '" text-anchor="middle" font-family="Arial,sans-serif" font-size="10" fill="#64748b">' + wait_msg + '</text>');
    svg_parts.push('</g>');
    return;
  }

  // quiet compressed-gap bands for compressed introns adjacent to base-resolution segments
  var seq_inner_h = SAI2_SEQ_H - 2;
  var comp_segs = seq_layout.compressed || [];
  for (var ci = 0; ci < comp_segs.length; ci++) {
    var cseg = comp_segs[ci];
    var cx1 = x_of(cseg.s);
    var cx2 = x_of(cseg.e);
    var cl = Math.min(cx1, cx2) + 4;
    var cr = Math.max(cx1, cx2) - 4;
    if (cr - cl >= 2) {
      svg_parts.push('<rect x="' + cl.toFixed(1) + '" y="' + (SAI2_SEQ_Y_TOP + 1) + '" width="' + (cr - cl).toFixed(1) + '" height="' + seq_inner_h + '" fill="#f1f5f9"/>');
      if (cr - cl >= 22) {
        svg_parts.push('<text x="' + ((cl + cr) * 0.5).toFixed(1) + '" y="' + SAI2_SEQ_TEXT_Y + '" text-anchor="middle" font-family="Arial,sans-serif" font-size="10" fill="#94a3b8" class="sai2-seq-base">\u00b7\u00b7\u00b7</text>');
      }
    }
  }

  // subtle REF highlight background behind base letters when variant sits in an eligible segment
  var eligible = seq_layout.eligible || [];
  var var_info = sai2_format_variant_alt(data.ref, data.alt, x_of.flipped);
  var var_start = data.pos;
  var var_end = data.pos + Math.max(1, (data.ref || '').length) - 1;
  var var_tip = sai2_esc_html(
    (data.cName || '') + ' (' + data.chrom + ':' + data.pos.toLocaleString() + ' ' + (data.ref || '') + '>' + (data.alt || '') + ')'
  );
  var var_overlay = null;

  if (var_info) {
    if (var_info.kind === 'snv') {
      for (var vs = 0; vs < eligible.length; vs++) {
        if (eligible[vs].s <= var_start && var_start <= eligible[vs].e) {
          var cell_w = Math.max(7.5, Math.min(SAI2_SEQ_H, eligible[vs].pxPerBp));
          var vx = x_of(var_start);
          svg_parts.push('<g class="sai2-interactive" data-tip="' + var_tip + '"><rect x="' + (vx - cell_w * 0.5).toFixed(1) + '" y="' + (SAI2_SEQ_Y_TOP + 1) + '" width="' + cell_w.toFixed(1) + '" height="' + seq_inner_h + '" rx="1.5" fill="#fee2e2" stroke="' + SAI2_GAIN_COL + '" stroke-width="0.9"/></g>');
          var_overlay = { kind: 'snv', ax: vx };
          break;
        }
      }
    }
    else if (var_info.kind === 'del') {
      var del_s = var_start + var_info.delStartOffset;
      var del_e = var_start + var_info.delEndOffset;
      for (var vd = 0; vd < eligible.length; vd++) {
        if (eligible[vd].s <= del_e && eligible[vd].e >= del_s) {
          var hi_ds = Math.max(del_s, eligible[vd].s);
          var hi_de = Math.min(del_e, eligible[vd].e);
          var dx1 = x_of(hi_ds);
          var dx2 = x_of(hi_de);
          var d_half = Math.max(3.75, Math.min(9, eligible[vd].pxPerBp * 0.5));
          var dl = Math.min(dx1, dx2) - d_half;
          var dr = Math.max(dx1, dx2) + d_half;
          svg_parts.push('<g class="sai2-interactive" data-tip="' + var_tip + '"><rect x="' + dl.toFixed(1) + '" y="' + (SAI2_SEQ_Y_TOP + 1) + '" width="' + (dr - dl).toFixed(1) + '" height="' + seq_inner_h + '" rx="1.5" fill="#fee2e2" stroke="' + SAI2_GAIN_COL + '" stroke-width="0.9"/></g>');
          var_overlay = { kind: 'del', l: dl, r: dr, ax: (dl + dr) * 0.5 };
          break;
        }
      }
    }
    else if (var_info.kind === 'ins') {
      for (var vi = 0; vi < eligible.length; vi++) {
        if (eligible[vi].s <= var_start + 1 && eligible[vi].e >= var_start) {
          var ix = x_of(var_start + 0.5);
          var_overlay = { kind: 'ins', ax: ix };
          break;
        }
      }
    }
    else if (var_info.kind === 'complex') {
      for (var vc = 0; vc < eligible.length; vc++) {
        if (eligible[vc].s <= var_end && eligible[vc].e >= var_start) {
          var hi_cs = Math.max(var_start, eligible[vc].s);
          var hi_ce = Math.min(var_end, eligible[vc].e);
          var cx_a = x_of(hi_cs);
          var cx_b = x_of(hi_ce);
          var c_half = Math.max(3.75, Math.min(9, eligible[vc].pxPerBp * 0.5));
          var c_l = Math.min(cx_a, cx_b) - c_half;
          var c_r = Math.max(cx_a, cx_b) + c_half;
          svg_parts.push('<g class="sai2-interactive" data-tip="' + var_tip + '"><rect x="' + c_l.toFixed(1) + '" y="' + (SAI2_SEQ_Y_TOP + 1) + '" width="' + (c_r - c_l).toFixed(1) + '" height="' + seq_inner_h + '" rx="1.5" fill="#fee2e2" stroke="' + SAI2_GAIN_COL + '" stroke-width="0.9"/></g>');
          var_overlay = { kind: 'complex', ax: (c_l + c_r) * 0.5 };
          break;
        }
      }
    }
  }

  // render cached nucleotide bases at exact genomic positions
  var drawn_bases = 0;
  var vis_missing_chunks = [];
  for (var ei = 0; ei < eligible.length; ei++) {
    var eseg = eligible[ei];
    var fsize = eseg.pxPerBp < 9.0 ? '9.5' : '10.5';
    for (var g = eseg.s; g <= eseg.e; g++) {
      var raw_base = sai2_lookup_cached_base(g, state.seq_cache);
      if (raw_base === undefined) {
        var mc = sai2_chunk_index(g);
        if (vis_missing_chunks.indexOf(mc) === -1) {
          vis_missing_chunks.push(mc);
        }
        continue;
      }
      if (raw_base === null) {
        continue;
      }
      var disp_base = x_of.flipped ? sai2_complement_base(raw_base) : raw_base.toUpperCase();
      var base_col = sai2_base_color(disp_base);
      var bx = x_of(g);
      svg_parts.push('<text class="sai2-seq-base" x="' + bx.toFixed(1) + '" y="' + SAI2_SEQ_TEXT_Y + '" text-anchor="middle" font-family="\'SFMono-Regular\',Consolas,\'Liberation Mono\',Menlo,monospace" font-size="' + fsize + '" font-weight="700" fill="' + base_col + '">' + disp_base + '</text>');
      drawn_bases++;
    }
  }

  // draw deletion strikethrough, insertion caret, and oriented ALT indicator row (y=383, inside clipPath)
  if (var_info && var_overlay) {
    if (var_overlay.kind === 'del') {
      svg_parts.push('<line x1="' + (var_overlay.l + 1).toFixed(1) + '" y1="' + SAI2_SEQ_MID_Y + '" x2="' + (var_overlay.r - 1).toFixed(1) + '" y2="' + SAI2_SEQ_MID_Y + '" stroke="' + SAI2_GAIN_COL + '" stroke-width="1.2" class="sai2-seq-base"/>');
    }
    else if (var_overlay.kind === 'ins') {
      var caret_y1 = SAI2_SEQ_Y_TOP + SAI2_SEQ_CARET_PAD;
      var caret_y2 = SAI2_SEQ_Y_BOT - SAI2_SEQ_CARET_PAD;
      svg_parts.push('<g class="sai2-interactive" data-tip="' + var_tip + '">');
      svg_parts.push('<rect x="' + (var_overlay.ax - 4).toFixed(1) + '" y="' + SAI2_SEQ_Y_TOP + '" width="8" height="' + SAI2_SEQ_H + '" fill="transparent"/>');
      svg_parts.push('<line x1="' + var_overlay.ax.toFixed(1) + '" y1="' + caret_y1 + '" x2="' + var_overlay.ax.toFixed(1) + '" y2="' + caret_y2 + '" stroke="' + SAI2_GAIN_COL + '" stroke-width="1.6"/>');
      svg_parts.push('<line x1="' + (var_overlay.ax - 2.5).toFixed(1) + '" y1="' + caret_y1 + '" x2="' + (var_overlay.ax + 2.5).toFixed(1) + '" y2="' + caret_y1 + '" stroke="' + SAI2_GAIN_COL + '" stroke-width="1.4"/>');
      svg_parts.push('<line x1="' + (var_overlay.ax - 2.5).toFixed(1) + '" y1="' + caret_y2 + '" x2="' + (var_overlay.ax + 2.5).toFixed(1) + '" y2="' + caret_y2 + '" stroke="' + SAI2_GAIN_COL + '" stroke-width="1.4"/>');
      svg_parts.push('</g>');
    }
    var alt_x = Math.max(x_left + 22, Math.min(x_right - 22, var_overlay.ax));
    svg_parts.push('<g class="sai2-interactive" data-tip="' + var_tip + '"><text x="' + alt_x.toFixed(1) + '" y="' + SAI2_SEQ_ALT_Y + '" text-anchor="middle" font-family="\'SFMono-Regular\',Consolas,\'Liberation Mono\',Menlo,monospace" font-size="9.5" font-weight="700" fill="' + var_info.color + '">' + sai2_esc_html(var_info.label) + '</text></g>');
  }

  if (vis_missing_chunks.length) {
    var vis_active = Boolean(state.seq_fetch_timer) || sai2_has_inflight_chunk(vis_missing_chunks, state);
    var vis_failed = !vis_active && sai2_has_recent_failed_chunk(vis_missing_chunks, state, Date.now());
    if (vis_failed) {
      var fail_y = drawn_bases === 0 ? SAI2_SEQ_TEXT_Y : SAI2_SEQ_ALT_Y;
      var fail_x = drawn_bases === 0 ? x_mid : (x_right - 4);
      var fail_anc = drawn_bases === 0 ? 'middle' : 'end';
      svg_parts.push('<text x="' + fail_x.toFixed(1) + '" y="' + fail_y + '" text-anchor="' + fail_anc + '" font-family="Arial,sans-serif" font-size="9.5" fill="#64748b">GRCh38 sequence temporarily unavailable</text>');
    }
    else if (drawn_bases === 0) {
      svg_parts.push('<text x="' + x_mid.toFixed(1) + '" y="' + SAI2_SEQ_TEXT_Y + '" text-anchor="middle" font-family="Arial,sans-serif" font-size="10" fill="#64748b">Loading GRCh38 sequence\u2026</text>');
    }
  }

  svg_parts.push('</g>');
}

function apply_sai2_outcome_opacity() {
  if (!sai2_state) {
    return;
  }
  var target = sai2_state.hover_oid || (sai2_state.filter_oid !== 'all' ? sai2_state.filter_oid : null);

  var arc_groups = document.querySelectorAll('#sai2_svg .sai2-arc-grp');
  for (var i = 0; i < arc_groups.length; i++) {
    var grp = arc_groups[i];
    if (!target) {
      grp.style.opacity = '1';
    }
    else {
      var oids = grp.dataset.oids ? grp.dataset.oids.split(',') : [];
      grp.style.opacity = (oids.indexOf(target) !== -1) ? '1' : '0.15';
    }
  }

  var active_only = document.querySelectorAll('#sai2_svg .sai2-only-active');
  for (var j = 0; j < active_only.length; j++) {
    var item = active_only[j];
    var a_oids = item.dataset.oids ? item.dataset.oids.split(',') : [];
    item.style.display = (target && a_oids.indexOf(target) !== -1) ? 'inline' : 'none';
  }

  var skip_exons = document.querySelectorAll('#sai2_svg .sai2-canon-exon[data-skipped-by]');
  for (var k = 0; k < skip_exons.length; k++) {
    var rect = skip_exons[k];
    var s_oids = rect.dataset.skippedBy.split(',');
    var is_skipped = Boolean(target && s_oids.indexOf(target) !== -1);
    rect.setAttribute('fill-opacity', is_skipped ? '0.22' : '0.80');
    rect.setAttribute('stroke-opacity', is_skipped ? '0.90' : '0');
    rect.setAttribute('stroke-dasharray', is_skipped ? '3,2' : '');
  }
}

function annotate_spliceai2_alt_tx(btnEl) {
  if (!btnEl || btnEl.disabled) {
    return;
  }
  btnEl.disabled = true;

  var statusEl = null;
  if (btnEl.parentNode && typeof btnEl.parentNode.querySelector === 'function') {
    statusEl = btnEl.parentNode.querySelector('.sai2-alt-status');
  }
  if (!statusEl && btnEl.nextSibling) {
    var sib = btnEl.nextSibling;
    while (sib) {
      if (sib.nodeType === 1 && sib.className && sib.className.indexOf('sai2-alt-status') !== -1) {
        statusEl = sib;
        break;
      }
      sib = sib.nextSibling;
    }
  }

  var refseq = btnEl.getAttribute ? (btnEl.getAttribute('data-refseq') || '') : '';
  var endpointUrl = btnEl.getAttribute ? (btnEl.getAttribute('data-url') || '') : '';
  var csrfToken = btnEl.getAttribute ? (btnEl.getAttribute('data-csrf') || '') : '';
  var geneUrl = btnEl.getAttribute ? (btnEl.getAttribute('data-gene-url') || '') : '';
  refseq = String(refseq).replace(/^\s+|\s+$/g, '');
  endpointUrl = String(endpointUrl).replace(/^\s+|\s+$/g, '');
  csrfToken = String(csrfToken).replace(/^\s+|\s+$/g, '');
  geneUrl = String(geneUrl).replace(/^\s+|\s+$/g, '');

  var validVariantUrlRe = /^\/api\/variant\/[1-9]\d*\/browser\/?$/;
  var validGeneUrlRe = /^\/gene\/[A-Za-z0-9_-]+$/;
  var validEndpointRe = /^\/(?!\/)[A-Za-z0-9_\/-]+$/;

  function clearStatus() {
    if (!statusEl) {
      return;
    }
    while (statusEl.firstChild) {
      statusEl.removeChild(statusEl.firstChild);
    }
  }

  function renderError(msg) {
    clearStatus();
    if (statusEl && typeof document !== 'undefined' && typeof document.createElement === 'function') {
      var errSpan = document.createElement('span');
      errSpan.className = 'w3-text-red';
      errSpan.textContent = msg;
      statusEl.appendChild(errSpan);
      if (geneUrl && validGeneUrlRe.test(geneUrl)) {
        statusEl.appendChild(document.createTextNode(' '));
        var fallbackLink = document.createElement('a');
        fallbackLink.setAttribute('href', geneUrl);
        fallbackLink.setAttribute('target', '_blank');
        fallbackLink.setAttribute('rel', 'noopener noreferrer');
        fallbackLink.textContent = '(Open gene page)';
        statusEl.appendChild(fallbackLink);
      }
    }
    btnEl.disabled = false;
  }

  function readDomValue(elId) {
    if (typeof document !== 'undefined' && typeof document.getElementById === 'function') {
      var el = document.getElementById(elId);
      if (el && typeof el.value === 'string') {
        return el.value.replace(/^\s+|\s+$/g, '');
      }
    }
    if (typeof $ !== 'undefined') {
      var jqEl = $('#' + elId);
      if (jqEl && jqEl.length && typeof jqEl.val === 'function') {
        return String(jqEl.val() || '').replace(/^\s+|\s+$/g, '');
      }
    }
    return '';
  }

  var variantId = readDomValue('variant_id');
  var validVariantIdRe = /^[1-9]\d{0,9}$/;

  if (!variantId || !validVariantIdRe.test(variantId) || !refseq || !endpointUrl || !validEndpointRe.test(endpointUrl)) {
    renderError('Unable to start annotation: missing variant parameters.');
    return;
  }
  if (typeof $ === 'undefined' || typeof $.ajax !== 'function') {
    renderError('Unable to start annotation: AJAX client unavailable.');
    return;
  }

  clearStatus();
  if (statusEl && typeof document !== 'undefined' && typeof document.createElement === 'function') {
    var spinIcon = document.createElement('i');
    spinIcon.className = 'fa fa-spinner w3-spin';
    spinIcon.setAttribute('aria-hidden', 'true');
    statusEl.appendChild(spinIcon);
    statusEl.appendChild(document.createTextNode(' Annotating on ' + refseq + '...'));
  }

  var reqHeaders = {};
  if (csrfToken) {
    reqHeaders['X-CSRFToken'] = csrfToken;
  }

  $.ajax({
    type: 'POST',
    url: endpointUrl,
    dataType: 'json',
    headers: reqHeaders,
    data: {
      variant_id: variantId,
      refseq: refseq
    }
  })
  .done(function(data) {
    if (data && typeof data.url === 'string' && validVariantUrlRe.test(data.url)) {
      clearStatus();
      if (btnEl.style) {
        btnEl.style.display = 'none';
      }
      if (statusEl && typeof document !== 'undefined' && typeof document.createElement === 'function') {
        var linkEl = document.createElement('a');
        linkEl.setAttribute('href', data.url);
        linkEl.textContent = (data.label && typeof data.label === 'string') ? data.label : ('Open ' + refseq);
        linkEl.onclick = function() {
          if (typeof show_loader === 'function') {
            show_loader();
          }
        };
        statusEl.appendChild(linkEl);
      }
      if (typeof show_loader === 'function') {
        show_loader();
      }
      if (typeof window !== 'undefined' && window.location && typeof window.location.assign === 'function') {
        window.location.assign(data.url);
      }
    }
    else if (data && typeof data.mobidetails_error === 'string' && data.mobidetails_error) {
      renderError(data.mobidetails_error);
    }
    else {
      renderError('Unexpected response while annotating on ' + refseq + '.');
    }
  })
  .fail(function(xhr) {
    var errMsg = 'Annotation failed on ' + refseq + '. Please retry.';
    if (xhr && xhr.responseJSON && typeof xhr.responseJSON.mobidetails_error === 'string' && xhr.responseJSON.mobidetails_error) {
      errMsg = xhr.responseJSON.mobidetails_error;
    }
    else if (xhr && typeof xhr.responseText === 'string' && xhr.responseText) {
      try {
        var parsed = JSON.parse(xhr.responseText);
        if (parsed && typeof parsed.mobidetails_error === 'string' && parsed.mobidetails_error) {
          errMsg = parsed.mobidetails_error;
        }
      }
      catch (e) {
        // Keep generic fallback message on non-JSON error payloads
      }
    }
    renderError(errMsg);
  });
}
