import os
import re
import datetime
import psycopg2
import psycopg2.extras
import tabix
import urllib3
import certifi
import requests
import json
import yaml
import twobitreader
import tempfile
import subprocess
import gzip
import bgzip
import pyBigWig
import numpy as np
from cyvcf2 import VCF

from urllib.parse import urlparse
from flask import (
    url_for, request, render_template, current_app as app, g
)
from flask_mail import Message
# from werkzeug.urls import url_parse
# from . import config
from MobiDetailsApp import mail

app_path = os.path.dirname(os.path.realpath(__file__))
# get config file with paths, etc
with open('{}/sql/md_resources.yaml'.format(app_path), "r") as resources_file:
    resources = yaml.safe_load(resources_file)
# resources = yaml.safe_load(open('{}/sql/md_resources.yaml'.format(app_path)))

host = resources['host']
# user_agent_list = resources['user_agent_list']
regexp = resources['regexp']

api_agent = resources['api_agent']
user_agent = resources['user_agent']

ext_exe = resources['ext_exe']
ext_exe['maxentscan5'] = '{0}{1}'.format(
    app_path, resources['ext_exe']['maxentscan5']
)
ext_exe['maxentscan3'] = '{0}{1}'.format(
    app_path, resources['ext_exe']['maxentscan3']
)


def get_resource_current_version(resource_dir, regexp, excluded_date=None):
    files = os.listdir(resource_dir)
    dates = []
    for current_file in files:
        match_obj = re.search(rf'{regexp}$', current_file)
        if match_obj:
            if excluded_date and \
                    excluded_date == match_obj.group(1):
                continue
            dates.append(match_obj.group(1))
    return max(dates)


one2three = resources['one2three']
three2one = resources['three2one']
mobideepGraphPosition = resources['mobideepGraphPosition']
caddPhredThresholds = resources['caddPhredThresholds']
urls = resources['urls']
local_files = resources['local_files']
local_files['alphagenome']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['alphagenome']['rel_path']
)
local_files['alphamissense']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['alphamissense']['rel_path']
)
local_files['alphamissense_hg19']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['alphamissense_hg19']['rel_path']
)
local_files['absplice']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['absplice']['rel_path']
)
local_files['biomnis']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['biomnis']['rel_path']
)
local_files['cadd']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['cadd']['rel_path']
)
local_files['cadd_indels']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['cadd_indels']['rel_path']
)
local_files['clinpred']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['clinpred']['rel_path']
)
clingen_version = get_resource_current_version(
    '{0}{1}'.format(app_path, local_files['clingen_criteria_specification']['rel_path']),
    r'clingenCriteriaSpec_(\d+).json'
)
local_files['clingen_criteria_specification']['abs_path'] = '{0}{1}clingenCriteriaSpec_last.json'.format(
    app_path, local_files['clingen_criteria_specification']['rel_path']
)
local_files['clingen_criteria_specification_index'] = {}
local_files['clingen_criteria_specification_index']['abs_path'] = '{0}{1}clingenCriteriaSpec_last.txt'.format(
    app_path, local_files['clingen_criteria_specification']['rel_path']
)
clinvar_version = get_resource_current_version(
    '{0}{1}'.format(app_path, local_files['clinvar_hg38']['rel_path']),
    r'clinvar_(\d+).vcf.gz'
)
local_files['clinvar_hg38']['abs_path'] = '{0}{1}clinvar_{2}.vcf.gz'.format(
    app_path,
    local_files['clinvar_hg38']['rel_path'],
    clinvar_version
)
local_files['dbmts']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['dbmts']['rel_path']
)
local_files['dbnsfp']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['dbnsfp']['rel_path']
)
local_files['dbscsnv']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['dbscsnv']['rel_path']
)
local_files['dbsnp']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['dbsnp']['rel_path']
)
local_files['episignature']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['episignature']['rel_path']
)
local_files['exons_enhancers']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['exons_enhancers']['rel_path']
)
local_files['frog_gene_list']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['frog_gene_list']['rel_path']
)
local_files['gnomad_exome_hg19']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['gnomad_exome_hg19']['rel_path']
)
local_files['gnomad_genome_hg19']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['gnomad_genome_hg19']['rel_path']
)
local_files['gnomad_exome_hg38']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['gnomad_exome_hg38']['rel_path']
)
local_files['gnomad_genome_hg38']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['gnomad_genome_hg38']['rel_path']
)
local_files['gnomad_3']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['gnomad_3']['rel_path']
)
local_files['gnomad_4_exome']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['gnomad_4_exome']['rel_path']
)
local_files['gnomad_4_genome']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['gnomad_4_genome']['rel_path']
)
# local_files['hgnc_full_set']['abs_path'] = '{0}{1}'.format(
#     app_path, local_files['hgnc_full_set']['rel_path']
# )
local_files['human_genome_hg38']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['human_genome_hg38']['rel_path']
)
local_files['lovd_ref']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['lovd_ref']['rel_path']
)
local_files['lovd_api_json']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['lovd_api_json']['rel_path']
)
local_files['mavedb']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['mavedb']['rel_path']
)
local_files['maxentscan']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['maxentscan']['rel_path']
)
local_files['metadome']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['metadome']['rel_path']
)
local_files['mistic']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['mistic']['rel_path']
)
local_files['morfeedb']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['morfeedb']['rel_path']
)
local_files['morfeedb_folder']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['morfeedb_folder']['rel_path']
)
local_files['ms_visual_gnomad']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['ms_visual_gnomad']['rel_path']
)
local_files['ms_visual_clinvar']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['ms_visual_clinvar']['rel_path']
)
local_files['ncboost']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['ncboost']['rel_path']
)
oncokb_genes_version = get_resource_current_version(
    '{0}{1}'.format(app_path, local_files['oncokb_genes']['rel_path']),
    r'cancerGeneList_(\d+).tsv'
)
local_files['oncokb_genes']['abs_path'] = '{0}{1}cancerGeneList_{2}.tsv'.format(
    app_path,
    local_files['oncokb_genes']['rel_path'],
    oncokb_genes_version
)
local_files['promoterai']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['promoterai']['rel_path']
)
local_files['revel']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['revel']['rel_path']
)
local_files['revel_hg19']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['revel_hg19']['rel_path']
)
local_files['spip']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['spip']['rel_path']
)
local_files['spliceai_folder']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['spliceai_folder']['rel_path']
)
local_files['spliceai_snvs']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['spliceai_snvs']['rel_path']
)
local_files['spliceai_indels']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['spliceai_indels']['rel_path']
)
local_files['spliceai2_folder']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['spliceai2_folder']['rel_path']
)
local_files['synmall']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['synmall']['rel_path']
)
local_files['uniprot']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['uniprot']['rel_path']
)
local_files['variant_validator']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['variant_validator']['rel_path']
)

# new additions for MOBIDEEP
local_files['gpnmsa']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['gpnmsa']['rel_path']
)
local_files['remm']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['remm']['rel_path']
)
local_files['cactus241way_bw']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['cactus241way_bw']['rel_path']
)
local_files['phylop_primates_bw']['abs_path'] = '{0}{1}'.format(
    app_path, local_files['phylop_primates_bw']['rel_path']
)


predictor_thresholds = resources['predictor_thresholds']
predictor_colors = resources['predictor_colors']
predictors_translations = resources['predictors_translations']
complement = resources['complement']
hidden_external_tools = resources['hidden_external_tools']
external_tools = resources['external_tools']
for tool in external_tools:
    if re.search(r'^\d+$', external_tools[tool]['paper']):
        external_tools[tool]['paper'] = '{0}{1}'.format(
            urls['ncbi_pubmed'], external_tools[tool]['paper']
        )
    elif external_tools[tool]['paper'] == 'None':
        external_tools[tool]['paper'] = None
external_tools['ClinVar']['version'] = 'v{}'.format(
    clinvar_version
)
external_tools['ClinGenSpecificationRegistry']['version'] = 'v{}'.format(
    clingen_version
)
external_tools['OncoKBGenes']['version'] = 'v{}'.format(
    oncokb_genes_version
)
acmg_criteria = resources['acmg']
lovd_effect = resources['lovd_effect']
spip_headers = resources['spip_headers']
spip_annotations = resources['spip_annotations']
clinvar_review_status = resources['clinvar_review_status']
canvar_genes = resources['canvar_genes']
countries = resources['countries']

# create a poolmanager
http = urllib3.PoolManager(
    cert_reqs='CERT_REQUIRED',
    ca_certs=certifi.where(),
    timeout=urllib3.Timeout(connect=1.0, read=5.0)
)


def validate_url(url):
    try:
        result = urlparse(url)
        # return '{0}://{1}{2}'.format(result.scheme, result.netloc, result.path)
        return all([result.scheme, result.netloc, result.path])
    except Exception:
        return False


def parse_url(url):
    # if validate_url(url):
        # result = urlparse(url)
        # return [result.scheme, result.netloc, result.path, result.params, result.query, result.fragment, result.username, result.password, result.hostname, result.port]
    # scheme, netloc, path, params, query, fragment, username, password, hostname, port
    return urlparse(url)


def reverse_complement(seq):
    return "".join(complement[base] for base in reversed(seq.upper()))


def clean_var_name(variant):
    variant = re.sub(r'^[cCnNpPgG]\.', '', variant)
    variant = re.sub(r'\(', '', variant)
    variant = re.sub(r'\)', '', variant)
    if re.search('>', variant):
        variant = variant.upper()
    elif re.search('d[eu][lp]', variant):
        match_obj = re.search(r'^(.+d[eu][lp])[ATCGatcg]+$', variant)
        if match_obj:
            variant = match_obj.group(1)
        else:
            match_obj = re.search(r'^(.+del)[ATCGatcg]+ins([ACTGactg])$', variant)
            if match_obj:
                variant = '{0}ins{1}'.format(match_obj.group(1), match_obj.group(2).upper())
    return variant


def three2one_fct(var):
    var = clean_var_name(var)
    match_object = re.search(r'^(\w{3})(\d+)(\w{3}|[X\*=])$', var)
    if match_object:
        if re.search('d[ue][pl]', match_object.group(3)):
            return three2one[match_object.group(1).capitalize()] + \
                match_object.group(2) + \
                match_object.group(3)
        else:
            return three2one[match_object.group(1).capitalize()] + \
                match_object.group(2) + \
                three2one[match_object.group(3).capitalize()]
    match_object = re.search(r'^(\w{3})(\d+_)(\w{3})(\d+.+)$', var)
    if match_object:
        return three2one[match_object.group(1)].capitalize() + \
            match_object.group(2) + \
            three2one[match_object.group(3)].capitalize() + \
            match_object.group(4)
    match_object = re.search(r'^(\w{3})(\d+)\w{3}fsTer\d+$', var)
    if match_object:
        return three2one[match_object.group(1)].capitalize() + \
            match_object.group(2) + \
            'fs'
    # ex for Met136delinsIleTer for oncoKB we must return * in the end
    match_object = re.search(r'^(\w{3})(\d+)(\w+)Ter$', var)
    if match_object:
        return three2one[match_object.group(1)].capitalize() + \
            match_object.group(2) + \
            match_object.group(3) + \
            '*'
    return None


def one2three_fct(var):
    var = clean_var_name(var)
    match_object = re.search(r'^(\w{1})(\d+)([\w\*=]{1})$', var)
    if match_object:
        return one2three[match_object.group(1).capitalize()] + \
            match_object.group(2) + \
            one2three[match_object.group(3).capitalize()]
    match_object = re.search(r'^(\w{1})(\d+)(d[ue][pl])$', var)
    if match_object:
        return one2three[match_object.group(1).capitalize()] + \
            match_object.group(2) + \
            match_object.group(3)
    match_object = re.search(r'^(\w{1})(\d+_)(\w{1})(\d+.+)$', var)
    if match_object:
        return one2three[match_object.group(1).capitalize()] + \
            match_object.group(2) + \
            one2three[match_object.group(3).capitalize()] + \
            match_object.group(4)
    return None


def get_ncbi_chr_name(db, chr_name, genome):
    # get NCBI chr names from common names
    curs = db.cursor(cursor_factory=psycopg2.extras.DictCursor)
    if is_valid_full_chr(chr_name):
        short_chr = get_short_chr_name(chr_name)
        if short_chr:
            curs.execute(
                """
                SELECT ncbi_name
                FROM chromosomes
                WHERE genome_version = %s
                    AND name = %s
                """,
                (genome, short_chr)
            )
            ncbi_name = curs.fetchone()
            # print(ncbi_name)
            if ncbi_name:
                return ncbi_name
    return None


def get_common_chr_name(db, ncbi_name):
    # get common chr names from NCBI names
    curs = db.cursor(cursor_factory=psycopg2.extras.DictCursor)
    if is_valid_ncbi_chr(ncbi_name):
        curs.execute(
            """
            SELECT name, genome_version
            FROM chromosomes
            WHERE ncbi_name = %s
            """,
            (ncbi_name,)
        )
        res = curs.fetchone()
        if res:
            return res
    return None, None


def is_valid_full_chr(chr_name):  # chr name is valid?
    nochr_captured_regexp = regexp['nochr_captured']
    if re.search(rf'^[Cc][Hh][Rr]({nochr_captured_regexp})$', chr_name):
        return True
    return False


def get_short_chr_name(chr_name):  # get small chr name
    nochr_captured_regexp = regexp['nochr_captured']
    match_obj = re.search(
        rf'^[Cc][Hh][Rr]({nochr_captured_regexp})$', chr_name
    )
    if match_obj is not None:
        return match_obj.group(1)


def is_valid_chr(chr_name):  # chr name is valid?
    nochr_captured_regexp = regexp['nochr_captured']
    if re.search(rf'^({nochr_captured_regexp})$', chr_name):
        return True
    return False


def is_valid_ncbi_chr(chr_name):  # NCBI chr name is valid?
    if re.search(r'^[Nn][Cc]_0000\d{2}\.\d{1,2}$', chr_name):
        return True
    return False


def translate_genome_version(genome_version):
    if genome_version.upper() == 'GRCH38':
        return 'hg38'
    elif genome_version.upper() == 'GRCH37':
        return 'hg19'
    elif re.search(r'^[hH][gG][13][98]$', genome_version):
        return genome_version.lower()
    return 'wrong_genome_input'


def decompose_vcf_str(vcf_str):
    vcf_str_regexp = regexp['vcf_str_captured']
    match_obj = re.search(rf'^{vcf_str_regexp}$', vcf_str)
    if match_obj:
        return match_obj.group(1), int(match_obj.group(2)), match_obj.group(3).upper(), match_obj.group(4).upper()
    return None, None, None, None


def get_var_beginning(refseq):
    if refseq.startswith('NM_'):
        return 'c'
    elif refseq.startswith('NR_'):
        return 'n'
    return False


def decompose_transcript(transcript):
    ncbi_transcript_trunc_regexp = regexp['ncbi_transcript_trunc']
    match_obj = re.search(rf'^({ncbi_transcript_trunc_regexp})\.(\d{{1,2}})$', transcript)
    if match_obj:
        return match_obj.group(1), int(match_obj.group(2))
    return None, None


def get_var_genic_csq(var, hgvs_prefix=None):
    # linked to function below => quick assessment of csq
    if re.search(r'^[-\*]?\d+[\+-]', var):
        return 'intron'
    elif re.search(r'^\d+[^\+-]', var) and \
            hgvs_prefix == 'n':
        # elif re.search(r'^\*?\d+[^\+-]', var):
        return 'non_coding_exon'
    elif re.search(r'^\d+[^\+-]', var):
        return 'exon'
    elif re.search(r'^-', var):
        return '5UTR'
    elif re.search(r'^\*', var):
        return '3UTR'
    return None


def is_higher_genic_csq(new_csq, old_csq):
    # function to assess exon>intron>5UTR=3UTR (designed originally for vcf_str api endpoint)
    if new_csq == 'exon' or \
            new_csq == old_csq:
        return True
    elif new_csq != 'exon' and \
            old_csq == 'exon':
        return False
    elif new_csq == '5UTR' and \
            old_csq == 'intron':
        return False
    elif new_csq == '3UTR' and \
            old_csq == 'intron':
        return False
    return True


def get_pos_splice_site(pos, positions):
    # compute position relative to nearest splice site
    if positions is not None:
        # print("{0}-{1}-{2}".format(positions['segment_start'],pos,positions['segment_end']))
        if abs(int(positions['segment_end'])-int(pos)+1) <=\
                abs(int(positions['segment_start'])-int(pos)+1):
            # near from segment_end
            # always exons!!!!
            return [
                'donor',
                abs(int(positions['segment_end'])-int(pos))+1
            ]
        else:
            # near from segment_start
            return [
                'acceptor',
                abs(int(positions['segment_start'])-int(pos))+1
            ]
    return [None, None]


def get_pos_splice_site_intron(name):
    # get position of intronic variant to the nearest ss
    match_obj = re.search(r'^[\*-]?\d+([\+-])(\d+)[^\d_]', name)
    if match_obj:
        return [
            int(match_obj.group(2)),
            match_obj.group(1)
        ]
    match_obj = re.search(
        r'[\*-]?\d+([\+-])(\d+)_[\*-]?\d+[\+-](\d+)[^\d_]', name
    )
    if match_obj:
        return [
            min(
                int(match_obj.group(2)),
                int(match_obj.group(3))
            ),
            match_obj.group(1)
        ]
    if re.search(r'[\*-]?\d+[-]\d+_[\*-]?\d+[^\d_]', name):
        # overlapping variant e.g. -30-12_-8dup
        return [1, '-']
    return [None, None]


def get_pos_exon_canvas(pos, positions):
    # compute relative position in exon for canvas drawing
    if positions is not None:
        pos_from_beginning = abs(int(positions['segment_start'])-int(pos))+1
        # rel_pos = pos_from_beginning / positions['segment_size']
        # rel_pos_canvas = rel_pos * 200
        return [
            200 + int(
                round(
                    (int(pos_from_beginning) / int(positions['segment_size']))*200
                )
            ),
            int(positions['segment_size'])
        ]
    return None


def get_exon_neighbours(db, positions):
    # get introns names, numbers surrounding an exon
    prec_type = prec_number = fol_type = fol_number = None
    # preceeding segment if 5UTR or an intron
    if positions['number'] == 1:
        prec_type = "5'"
        prec_number = "UTR"
    else:
        prec_type = "intron"
        prec_number = positions['number'] - 1
    curs = db.cursor(cursor_factory=psycopg2.extras.DictCursor)
    # following segemnt is either an intron or 3UTR
    curs.execute(
        """
        SELECT number_of_exons
        FROM gene
        WHERE refseq = %s
        """,
        (positions['refseq'],)
    )
    res_nm = curs.fetchone()
    if res_nm['number_of_exons'] == positions['number']:
        fol_type = "3'"
        fol_number = "UTR"
    else:
        fol_type = "intron"
        fol_number = positions['number']
    return [prec_type, prec_number, fol_type, fol_number]


def get_exon_sequence(positions, chrom, strand):
    # get DNA sequence for a given exon
    chrom_regexp = regexp['nochr_chrom']
    ncbi_transcript_regexp = regexp['ncbi_transcript']
    if isinstance(positions['number'], int) and \
            re.search(rf'^{ncbi_transcript_regexp}$', positions['refseq']) and \
            re.search(rf'^{chrom_regexp}$', chrom) and \
            re.search(r'^[\+-]+', strand):
        genome = twobitreader.TwoBitFile(
            '{}.2bit'.format(local_files['human_genome_hg38']['abs_path'])
        )
        current_chrom = genome['chr{}'.format(chrom)]
        exon_start = int(positions['segment_start'])
        exon_end = int(positions['segment_end'])
        if exon_start < exon_end:
            exon_seq = current_chrom[exon_start-1:exon_end].upper()
        else:
            exon_seq = current_chrom[exon_end-1:exon_start].upper()
        if strand == '-':
            exon_seq = reverse_complement(exon_seq).upper()
        return exon_seq
    return 'Wrong or lacking parameter'


def get_exonic_substitution_position(var_cdna):
    # from 158C>T get 158
    match_obj = re.search(r'^[\*-]?(\d+)[ATCG]', var_cdna)
    if match_obj:
        return match_obj.group(1)
    return None


def get_substitution_nature(var_cdna):
    # from 158C>T or 158-1C>T get C>T
    match_obj = re.search(r'([ATCG]>[ATGC])$', var_cdna)
    if match_obj:
        return match_obj.group(1)
    return None


def get_exon_first_nt_cdna_position(positions, var_gpos, var_c):
    # we have a variant b and an exon start genomic position a,
    # we want to get the c. of the exon start genomic
    # -------<a====b===>----
    dist_from_beg = abs(int(positions['segment_start'])-int(var_gpos)) + 1
    var_cpos = get_exonic_substitution_position(var_c)
    first_nt_cdna_position = (int(var_cpos) - dist_from_beg)
    if first_nt_cdna_position > 0:
        first_nt_cdna_position += 1
    return first_nt_cdna_position


def get_aa_position(hgvs_p):  # get aa position fomr hgvs p. (3 letter)
    match_object = re.search(r'^\w{3}(\d+)_\w{3}(\d+)[^\d]+$', hgvs_p)
    if match_object:
        # return "{0}_{1}".format(match_object.group(1), match_object.group(2))
        return match_object.group(1), match_object.group(2)
    match_object = re.search(r'^\w{3}(\d+)[^\d]+.*$', hgvs_p)
    if match_object:
        return match_object.group(1), match_object.group(1)
    return None, None


def get_user_id(username, db):
    if username:
        curs = db.cursor(cursor_factory=psycopg2.extras.DictCursor)
        curs.execute(
            """
            SELECT id
            FROM mobiuser
            WHERE username = %s
            """,
            (username,)
        )
        res_user = curs.fetchone()
        if res_user:
            return res_user['id']
    return None


def define_lovd_class(acmg_classes, db):
    lovd_class = None
    if isinstance(acmg_classes, list):
        for acmg_class in acmg_classes:
            if (isinstance(acmg_class, list) or
                    isinstance(acmg_class, dict)) and \
                    'acmg_class' in acmg_class:
                # list => true DictRow from psycopg2
                # dict for pytest
                # print(acmg_classes)
                # print(acmg_class['acmg_class'])
                # 1st iteration
                if not lovd_class:
                    lovd_class = acmg2lovd(acmg_class['acmg_class'], db)
                # VUS => VUS
                if acmg_class['acmg_class'] == 3:
                    lovd_class = 'VUS'
                    break
                elif lovd_class != 'Conflicting':
                    # do sthg
                    if (acmg_class['acmg_class'] == 1 or
                            acmg_class['acmg_class'] == 2) and \
                            (lovd_class == 'Likely Pathogenic' or
                                lovd_class == 'Pathogenic'):
                        lovd_class = 'Conflicting'
                    elif (acmg_class['acmg_class'] == 4 or
                            acmg_class['acmg_class'] == 5) and \
                            (lovd_class == 'Likely benign' or
                                lovd_class == 'Benign'):
                        lovd_class = 'Conflicting'
                    elif (lovd_class == 'Benign' and
                            acmg_class['acmg_class'] == 2):
                        lovd_class = 'Likely benign'
                    elif (lovd_class == 'Likely benign' and
                            acmg_class['acmg_class'] == 1):
                        pass
                    elif (lovd_class == 'Pathogenic' and
                            acmg_class['acmg_class'] == 4):
                        lovd_class = 'Likely Pathogenic'
                    elif (lovd_class == 'Likely Pathogenic' and
                            acmg_class['acmg_class'] == 5):
                        pass
                    else:
                        lovd_class = acmg2lovd(acmg_class['acmg_class'], db)
                        # print('current acmg:{0} - current lovd: {1}'.format(
                        # acmg_class['acmg_class'], lovd_class))
    return lovd_class


def acmg2lovd(acmg_class, db):
    if isinstance(acmg_class, int):
        curs = db.cursor(cursor_factory=psycopg2.extras.DictCursor)
        curs.execute(
            """
            SELECT lovd_translation
            FROM valid_class
            WHERE acmg_class = %s
            """,
            (acmg_class,)
        )
        res_lovd_acmg = curs.fetchone()
        if res_lovd_acmg:
            return res_lovd_acmg[0]
    return None


def get_max_value_from_tabix_region(text, tabix_file, chrom, start_pos, end_pos):
    # when multiple values are requires, e.g. for deletions
    # open a file with tabix and look for a record:
    tb = tabix.open(tabix_file)
    query = "{0}:{1}-{2}".format(chrom, start_pos, end_pos)
    if text == 'ReMM':
        query = "chr{0}:{1}-{2}".format(chrom, start_pos, end_pos)
    try:
        records = tb.querys(query)
    except Exception as e:
        send_error_email(
            prepare_email_html(
                'MobiDetails error',
                """
                <p>A tabix failed</p><p>tabix {0} {1}<br />for region:{2}:{3}-{4}</p>
                """.format(
                    tabix_file, query, chrom, start_pos, end_pos
                )
            ),
            '[MobiDetails - Tabix Error]'
        )
        return 'Match failed in {}'.format(text)
    if isinstance(records, str):
        return records
    return records

#get the max value from an iterator


def max_val(iterator, i=2):
    ret = 0
    for val in iterator:
        if float(val[2]) < float(ret):
            continue
        else:
            ret = val[2]
    return ret

def get_value_from_tabix_file(text, tabix_file, var, variant_features, db=None):
    # open a file with tabix and look for a record:
    try:
        tb = tabix.open(tabix_file)
    except tabix.TabixError:
        return 'Match failed in {}'.format(text)
    query = "{0}:{1}-{2}".format(var['chr'], var['pos'], var['pos'])
    # for metadome we query the codon
    # by adding +1 for the second position we capture the correct line
    # no matter the position on the nt in the codon
    if text == 'MetaDome':
        if variant_features['prot_type'] == 'inframe deletion':
            start_pos, end_pos = compute_start_end_pos(var['g_name'])
            query = "chr{0}:{1}-{2}".format(var['chr'], int(start_pos), int(end_pos))
        else:
            query = "chr{0}:{1}-{2}".format(var['chr'], var['pos'], int(var['pos']) + int(variant_features['variant_size']))
    # for morfeedb which may return several lines
    record_list = []
    if re.match('gnomADv4', text) or \
            text == 'AbSplice' or \
            text == 'AlphaMissense' or \
            text == 'AlphaGenome' or \
            text == 'MorfeeDB' or \
            text == 'ReMM' or \
            text == 'PromoterAI' or \
            text == 'SpliceAI2Bed' or \
            text == 'SpliceAI2' or \
            (re.search('MISTIC', tabix_file) and
                var['chr'] == 'X'):
        query = "chr{0}:{1}-{2}".format(var['chr'], var['pos'], var['pos'])
    try:
        records = tb.querys(query)
    except tabix.TabixError:
        if text == 'AbSplice':
            # some files are just empty, e.g. 33867.tsv.gz
            # those return a 'query failed' error in tabix python module 
            return 'No significant score in {}'.format(text)
        else:
            return 'An error occured while querying {0} with query {1}'.format(text, query)
    except Exception as e:
        send_error_email(
            prepare_email_html(
                'MobiDetails error',
                """
                <p>A tabix failed</p><p>tabix {0} {1}<br />for variant:{2} with args: {3}</p>
                """.format(
                    tabix_file, query, var, e.args
                )
            ),
            '[MobiDetails - Tabix Error]'
        )
        return 'Match failed in {}'.format(text)
    if text == 'SpliceAI2Bed':
        try:
            bed_records = list(records)
        except Exception as e:
            send_error_email(
                prepare_email_html(
                    'MobiDetails error',
                    """
                    <p>A tabix failed</p><p>tabix {0} {1}<br />for variant:{2} with args: {3}</p>
                    """.format(
                        tabix_file, query, var, e.args
                    )
                ),
                '[MobiDetails - Tabix Error]'
            )
            return 'Match failed in {}'.format(text)
        # if any row provides BED6 strand (col 5 in +/-), count only intervals on the transcript strand
        # otherwise fall back to total record count for legacy BED3 files
        vf_strand = None
        if variant_features is not None and hasattr(variant_features, '__contains__') and 'strand' in variant_features:
            vf_strand = variant_features['strand']
        has_bed6 = any(len(rec) >= 6 and str(rec[5]).strip() in ('+', '-') for rec in bed_records)
        if vf_strand in ('+', '-') and has_bed6:
            same_strand_count = 0
            for rec in bed_records:
                if len(rec) >= 6 and str(rec[5]).strip() == vf_strand:
                    same_strand_count += 1
            return same_strand_count
        return len(bed_records)
    i = 3
    if re.search(
            r'(dbNSFP|whole_genome_SNVs|dbscSNV|promoterAI|dbMTS|revel|MISTIC|CADD/hg38/v1\.7/gnomad.genomes\.r4\.0\.indel)',
            tabix_file
            ) or \
            text == 'AbSplice' or \
            text == 'AlphaMissense' or \
            text == 'AlphaGenome' or \
            text == 'MorfeeDB'or \
            text == 'NCBoost' or \
            text == 'GPN-MSA' or \
            text == 'SpliceAI2':
        i -= 1
    if 'p_name' in variant_features and variant_features['p_name'] is not None:
        aa1, ppos, aa2 = decompose_missense(variant_features['p_name'])
    spliceai_last_record = ''
    sai2_matched = None
    sai2_antisense = None
    for record in records:
        # print(record)
        # ReMM is chr1    216422351       0.902701
        # no further validation needed
        if text == 'ReMM':
            return record
        elif text == 'MetaDome'and \
                variant_features['prot_type'] == 'missense' and \
                record[int(external_tools['MetaDome']['ref_aa_col'])] == aa1 and \
                record[int(external_tools['MetaDome']['protein_pos_col'])] == ppos and \
                record[int(external_tools['MetaDome']['refseq_ids_col'])] == variant_features['refseq'] and \
                record[int(external_tools['MetaDome']['sw_dn_ds_col'])]:
            # missense
            return record
        elif text == 'MetaDome'and \
                variant_features['prot_type'] == 'inframe deletion' and \
                record[int(external_tools['MetaDome']['refseq_ids_col'])] == variant_features['refseq'] and \
                record[int(external_tools['MetaDome']['sw_dn_ds_col'])]:
            # inframe deletion
            return records
        ref_list = re.split(',', record[i])
        alt_list = re.split(',', record[i+1])
        # print(record)
        # print('{}-{}-{}-{}'.format(var['pos_ref'], ref_list, var['pos_alt'], alt_list))
        if var['pos_ref'] in ref_list and \
                var['pos_alt'] in alt_list:
            if text == 'Biomnis':
                return record[int(external_tools['Biomnis_Exomes']['INFO_col'])]
            if re.search(r'revel', tabix_file):
                # need to validate amino acids - position can differ
                if aa1 == record[int(external_tools['REVEL']['ref_aa_col'])] and \
                        aa2 == record[int(external_tools['REVEL']['alt_aa_col'])]:
                    return record
            elif text == 'spliceAI':
                # overlapping genes return 2 or more lines for the same genomic position
                # we need to check the gene symbol, but what if we use a different?
                spliceai_gene_symbol = re.split('\|', record[7])[1]
                if spliceai_gene_symbol == variant_features['gene_symbol']:
                    # most likely
                    return record
                else:
                    # check whether we're able to find the correct symbol
                    curs = db.cursor(cursor_factory=psycopg2.extras.DictCursor)
                    curs.execute(
                        """
                        SELECT DISTINCT(gene_symbol)
                        FROM gene
                        WHERE UPPER(second_name) ~ CONCAT('(^|[,;])', %s, '([,;]|$)');
                        """,
                        (spliceai_gene_symbol.upper(),)
                    )
                    # may return several symbols, e.g. 'TN'
                    # WHERE UPPER(second_name) LIKE CONCAT('%%', UPPER(%s), '%%');
                    res_symbols = curs.fetchall()
                    if res_symbols:
                        for res_symbol in res_symbols:
                            if res_symbol['gene_symbol'] == variant_features['gene_symbol']:
                                # ok, return
                                return record
                        # still here, keep record in memory and move on
                        spliceai_last_record = record
                        next
                    else:
                        # gene_symbol not found, keep record in memory and move
                        spliceai_last_record = record
                        next
            elif text == 'AlphaMissense':
                # need to validate amino acids and position
                am_aa1, am_pos, am_aa2 = decompose_missense_one_letter(record[external_tools['AlphaMissense']['missense_col']])
                # if record[external_tools['AlphaMissense']['missense_col']] == '{}{}{}'.format(aa1, ppos, aa2):
                if am_aa1 == aa1 and \
                        am_aa2 == aa2:
                    return record
            elif re.search(r'dbNSFP', tabix_file):
                j = 4
                ppos_list = re.split(';', record[j+9])
                # print('{}-{}-{}-{}-{}-{}'.format(aa1, record[j], aa2, record[j+1], ppos, ppos_list))
                # dbNSFP is queried for non missense variants to get the eigen score
                if 'aa1' in locals() and \
                        'aa2' in locals() and \
                        aa1 == record[j] and \
                        aa2 == record[j+1] and \
                        ppos in ppos_list:
                    return record
                elif not 'aa1' in locals() or \
                        not 'aa2' in locals():
                    # no further check possible
                    return record
                return 'The dbNSFP entry does not match the amino-acid position. dnNSFP returns as possible amino-acid position for this variant {0}. dbNSFP'.format(ppos_list)
            elif text == 'MorfeeDB':
                # we'll match on the transcript without version and c.
                # we may find multiple transcripts and c. separated with ';' - assertion: transcripts and c. are always the same but the csq may vary
                tlist = re.split(';', record[int(external_tools['MorfeeDB']['refseq_transcript_col'])].replace(' ', ''))                
                vf_nover, ver = decompose_transcript(variant_features['refseq'])
                t_nover_list = []
                for t in tlist:
                    t_nover, ver = decompose_transcript(t)
                    t_nover_list.append(t_nover)
                if vf_nover in t_nover_list:
                    # check c.
                    c_list = re.split(';', record[int(external_tools['MorfeeDB']['hgvs_c'])].replace(' ', ''))
                    if 'c.{}'.format(variant_features['c_name']) in c_list:
                        record_list.append(record)
                else:
                    # check ENST as MANE for gencode can identify several NM
                    enst = re.split('[;.:]', record[int(external_tools['MorfeeDB']['enst_col'])])[0]
                    if enst == variant_features['enst']:
                        # check c.
                        c_list = re.split(';', record[int(external_tools['MorfeeDB']['hgvs_c'])].replace(' ', ''))
                        if 'c.{}'.format(variant_features['c_name']) in c_list:
                            record_list.append(record)
            elif text == 'SpliceAI2':
                # Verify exact genomic position (defensive for interval-indexed indel files)
                if len(record) <= 1 or record[1] != str(var['pos']):
                    continue
                # Backward-compatible fallback when callers/tests do not provide transcript strand
                if not isinstance(variant_features, dict) or \
                        'strand' not in variant_features or \
                        variant_features['strand'] not in ('+', '-'):
                    return record
                sai2_sum_col = int(external_tools['SpliceAI2']['summary_score_col'])
                # Keep the record matching the transcript strand; also track strong opposite-strand hits
                if len(record) > sai2_sum_col and record[4] == variant_features['strand']:
                    sai2_matched = record
                elif len(record) > sai2_sum_col and record[4] in ('+', '-'):
                    try:
                        if float(record[sai2_sum_col]) >= float(predictor_thresholds.get('spliceai2_mid', 0.25)):
                            sai2_antisense = record
                    except ValueError:
                        # skip malformed non-numeric opposite-strand summary score
                        continue
            else:
                return record
        elif re.search(r'(dbNSFP|revel|AlphaMissense)', tabix_file) and \
                variant_features['dna_type'] == 'indel' and \
                variant_features['prot_type'] == 'missense':
            # particular case delins resulting in missense e.g.
            # FLNC c.3715_3716delinsTT p.Pro1239Phe
            # aa1, ppos, aa2 = decompose_missense(variant_features['p_name'])
            if re.search(r'revel', tabix_file):
                # need to validate amino acids
                if aa1 == record[int(external_tools['REVEL']['ref_aa_col'])] and \
                        aa2 == record[int(external_tools['REVEL']['alt_aa_col'])]:
                    return record
            elif text == 'AlphaMissense':
                # need to validate amino acids and position
                am_aa1, am_pos, am_aa2 = decompose_missense_one_letter(record[external_tools['AlphaMissense']['missense_col']])
                # if record[external_tools['AlphaMissense']['missense_col']] == '{}{}{}'.format(aa1, ppos, aa2):
                if am_aa1 == aa1 and \
                        am_aa2 == aa2:
                    return record
            else:
                j = 4
                ppos_list = re.split(';', record[j+9])
                if aa1 == record[j] and \
                        aa2 == record[j+1] and \
                        ppos in ppos_list:
                    return record
    if text == 'SpliceAI2':
        if isinstance(variant_features, dict):
            variant_features['_sai2_antisense'] = sai2_antisense
        if sai2_matched is not None:
            return sai2_matched
        return 'No match in SpliceAI2'
    if text == 'spliceAI' and \
            spliceai_last_record != '':
        # we're here because we could not match spliceai gene_symbol and MD's
        # spliceai_last_record.append('spliceai_warning_gene_symbol_not_found')
        spliceai_last_record.append(spliceai_gene_symbol)
        return spliceai_last_record
    if text == 'AbSplice':
        return 'No significant score in {}'.format(text)
    if record_list:
        return record_list
    return 'No match in {}'.format(text)


# big wig files function


def get_bigwig_score(text, bigwig_file_path, var):
    """
    Fetches a score from a BigWig file for a given variant position.
    Args:
        text (str): Name of the tool/BigWig source (e.g., "CACTUS241way").
        bigwig_file_path (str): Absolute path to the .bw file.
        var (dict): Dictionary containing variant info, must have 'chr' and 'pos'.
                    'chr' is expected without "chr" prefix (e.g., "1", "X").

    Returns:
        float: The score if found and is a valid number.
        str: An error message or "No score found" message string on failure or no data.
    """
    bw = None
    query_chrom_raw = str(var.get('chr', ''))
    query_pos_str = str(var.get('pos', ''))

    if not query_chrom_raw or not query_pos_str:
        # This indicates a programming error before calling this function.
        return f"Invalid input for {text} (missing chr/pos)"

    # BigWig files usually require "chr" prefix.
    query_chrom_for_bw = query_chrom_raw
    if not query_chrom_for_bw.startswith("chr"):
        query_chrom_for_bw = f"chr{query_chrom_for_bw}"

    try:
        query_pos_1based = int(query_pos_str)
    except ValueError:
        # Bad position format
        return f"Invalid position for {text}: {query_pos_str}"

    try:
        bw = pyBigWig.open(bigwig_file_path)

        # Check if chromosome exists in the BigWig file
        if query_chrom_for_bw not in bw.chroms():
            return f"No score found in {text}" # Chromosome not present

        # pyBigWig.values uses 0-based start, 1-based end for query.
        start_0based = query_pos_1based - 1
        end_1based_exclusive = query_pos_1based # Query a single base [start, end)

        # Check if position is within chromosome bounds
        chrom_len = bw.chroms(query_chrom_for_bw)
        if not (0 <= start_0based < end_1based_exclusive <= chrom_len):
            return f"No score found in {text}" # Position out of bounds

        score_list = bw.values(query_chrom_for_bw, start_0based, end_1based_exclusive)

        if score_list: # If list is not empty
            score_value = score_list[0]

            # Check if score_value is None or NaN (Not a Number)
            if score_value is None: # pyBigWig might return None
                return f"No score found in {text}"
            
            # Check for float NaN (nan != nan is a common check) or numpy.nan
            is_nan_value = False
            if isinstance(score_value, float) and score_value != score_value:
                 is_nan_value = True
            else: # Check for numpy.nan if pyBigWig.numpy is available
                try:
                    if pyBigWig.numpy.isnan(score_value): # type: ignore
                        is_nan_value = True
                except (AttributeError, TypeError): # pyBigWig.numpy might not be exposed or score not numpy type
                    pass
            
            if not is_nan_value:
                return float(score_value) # Successfully got a valid float score
            else:
                return f"No score found in {text}" # Score was NaN
        else:
            # score_list was empty, meaning no data block covered that exact base
            return f"No score found in {text}"

    except FileNotFoundError:
        # good practice for BigWig as these files are essential.
        return f"Error accessing data from {text} (file missing)" # General error to caller
    except Exception as e:
        # Catch-all for truly unexpected errors during the BigWig processing.
        return f"Error accessing data from {text} (unexpected)"
    finally:
        if bw:
            try:
                bw.close()
            except Exception: # Don't let a close error mask the original error or cause a new one
                pass


def decompose_snvs_cname(c_name):
    # from c.928G>A or 928G>A to 928 and G>A
    match_obj = re.search(r'^[cn]?\.?(\d+)([ACGT]>[ACGT])', c_name)
    if match_obj:
        return match_obj.group(1), match_obj.group(2)
    return None, None


def decompose_missense(p_name):
    match_obj = re.search(r'^([A-Z][a-z]{2})(\d+)([A-Z][a-z]{2})$', p_name)
    if match_obj:
        return three2one[match_obj.group(1)], match_obj.group(2), three2one[match_obj.group(3)]
    return None, None, None


def decompose_missense_one_letter(p_name):
    match_obj = re.search(r'^([A-Z])(\d+)([A-Z])$', p_name)
    if match_obj:
        return match_obj.group(1), match_obj.group(2), match_obj.group(3)
    return None, None, None


def getdbNSFP_results(
        transcript_index, score_index, pred_index, sep,
        translation_mode, threshold_for_other,
        direction_for_other, dbnsfp_record):  # manage dbNSFP scores and values
    score = '.'
    pred = 'no prediction'
    star = ''
    try:
        # print('dbnsfp_record: {}'.format(dbnsfp_record[score_index]))
        score = re.split(
            '{}'.format(sep), dbnsfp_record[score_index]
        )[transcript_index]
        if pred_index != score_index:
            pred = predictors_translations[translation_mode][
                re.split(
                    '{}'.format(sep),
                    dbnsfp_record[pred_index]
                )[transcript_index]
            ]
            if score == '.':  # search most deleterious in other isoforms
                score, pred, star = get_most_other_deleterious_pred(
                    dbnsfp_record[score_index],
                    dbnsfp_record[pred_index],
                    threshold_for_other,
                    direction_for_other,
                    translation_mode
                )
    except Exception:
        try:
            score = dbnsfp_record[score_index]
            if pred_index != score_index:
                pred = predictors_translations[translation_mode][
                    dbnsfp_record[pred_index]
                ]
        except Exception:
            # if no prediction found, pass
            pass
    return score, pred, star


def get_splice_predictor_color(predictor, val):
    # returns an html color depending on spliceai score
    if val != '.':
        value = float(val)
        if predictor == 'spliceai2':
            _, t_min, t_mid, t_max = _get_spliceai2_thresholds()
            if value >= t_max:
                return predictor_colors['max']
            elif value >= t_mid:
                return predictor_colors['mid_effect']
            elif value >= t_min:
                return predictor_colors['small_effect']
            else:
                return predictor_colors['min']
        if value > predictor_thresholds['{0}_max'.format(predictor)]:
            return predictor_colors['max']
        elif value > predictor_thresholds['{0}_mid'.format(predictor)]:
            return predictor_colors['mid_effect']
        elif value > predictor_thresholds['{0}_min'.format(predictor)]:
            return predictor_colors['small_effect']
        else:
            return predictor_colors['min']
    return predictor_colors['no_effect']


def get_most_other_deleterious_pred(
        score, pred, threshold, direction, pred_type):
    # returns most deleterious score of predictors
    # when not found in desired transcript
    j = 0
    k = 0
    best_score = threshold
    for score in re.split(';', score):
        if direction == 'lt':
            if score != '.' and \
                    float(score) < float(best_score):
                best_score = score
                k = j
        else:
            if score != '.' and \
                    float(score) > float(best_score):
                best_score = score
                k = j
        j += 1
    if best_score != threshold:
        return best_score, predictors_translations[pred_type][re.split(';', pred)[k]], '*'
    return '.', 'no prediction', ''


def get_preditor_single_threshold_color(val, predictor):
    # returns an html color depending on a single threshold
    # function to get green or red
    if val != '.':
        value = float(val)
        if predictor == 'sift':
            value = 1-(float(val))
        if value > predictor_thresholds[predictor]:
            return predictor_colors['max']
        return predictor_colors['min']
    return predictor_colors['no_effect']


def get_preditor_single_threshold_reverted_color(val, predictor):
    # NOT USED ANYMORE 20250512
    # returns an html color depending on a single threshold
    # (reverted, e.g. for fathmm)
    # function to get green or red
    if val != '.':
        if float(val) < predictor_thresholds[predictor]:
            return predictor_colors['max']
        return predictor_colors['min']
    return predictor_colors['no_effect']


def get_preditor_double_threshold_color(val, predictor_min, predictor_max, mid_effect_color='mid_effect'):
    # returns an html color depending on a double threshold
    # function to get green or red
    if val != '.':
        value = float(val)
        if value > predictor_thresholds[predictor_max]:
            return predictor_colors['max']
        elif value > predictor_thresholds[predictor_min]:
            return predictor_colors[mid_effect_color]
        return predictor_colors['min']
    return predictor_colors['no_effect']


def get_preditor_double_threshold_reverted_color(val, predictor_min, predictor_max, mid_effect_color='mid_effect'):
    # returns an html color depending on a double threshold
    # (reverted, e.g. for popEVE)
    # function to get green or red
    if val != '.':
        value = float(val)
        if value > predictor_thresholds[predictor_min]:
            return predictor_colors['min']
        elif value < predictor_thresholds[predictor_max]:
            return predictor_colors['max']
        return predictor_colors[mid_effect_color]
    return predictor_colors['no_effect']


def get_metadome_colors(val):
    # returns a list of effect and color for metadome
    value = float(val)
    if value < predictor_thresholds['metadome_hintolerant']:
        return ['highly intolerant', predictor_colors['highly_intolerant']]
    if value < predictor_thresholds['metadome_intolerant']:
        return ['intolerant', predictor_colors['max']]
    elif value < predictor_thresholds['metadome_sintolerant']:
        return ['slightly intolerant', predictor_colors['mid_effect']]
    elif value < predictor_thresholds['metadome_neutral']:
        return ['neutral', predictor_colors['neutral']]
    elif value < predictor_thresholds['metadome_stolerant']:
        return ['slightly tolerant', predictor_colors['slightly_tolerant']]
    elif value < predictor_thresholds['metadome_tolerant']:
        return ['tolerant', predictor_colors['tolerant']]
    return ['highly tolerant', predictor_colors['highly_tolerant']]


def build_revel_pred(revel_score):
    # get a score and returns a prediction depending on revel significance thresholds
    if revel_score and \
            revel_score != '.':
        if float(revel_score) < 0.2:
            return predictors_translations['revel']['B']
        elif float(revel_score) > 0.5:
            return predictors_translations['revel']['D']
        return predictors_translations['revel']['U']
    return 'no prediction'


def compute_pos_end(g_name):
    # in ajax.py return end pos of a specific variant
    # receives g_name as 216420460C>A or 76885812_76885817del
    match_object = re.search(r'^(\d+)[ATGC]>', g_name)
    if match_object is not None:
        return match_object.group(1)
    else:
        match_object = re.search(r'_(\d+)[di]', g_name)
        if match_object is not None:
            return match_object.group(1)
        else:
            # case of single nt dels ins dup
            match_object = re.search(r'^(\d+)[d]', g_name)
            if match_object is not None:
                return match_object.group(1)
    return None


def compute_start_end_pos(name):
    # slightly different as above as start can differ
    # from VCF and HGVS - for variants > 1bp
    match_object = re.search(r'(\d+)_(\d+)[di=]', name)
    if match_object is not None:
        return match_object.group(1), match_object.group(2)
    else:
        match_object = re.search(r'^(\d+)[ATGC]>', name)
        if match_object is not None:
            return match_object.group(1), match_object.group(1)
        else:
            # single nt del or delins
            match_object = re.search(r'^(\d+)[d]', name)
            if match_object is not None:
                return match_object.group(1), match_object.group(1)
            else:
                # case where NM wt disagree with genomic wt
                if re.search(r'^\d+=', name):
                    return '-1', '-1'
    return None, None


def danger_panel(var, warning):  # to be used in create_var_vv
    begin_txt = 'VariantValidator error: '
    if var == '':
        begin_txt = ''
    return """
    <div class="w3-margin w3-panel w3-pale-red w3-leftbar w3-display-container">
        <span class="w3-button w3-ripple w3-display-topright w3-large" onclick="this.parentElement.style.display=\'none\'">X</span>
        <p><span><strong>{0}{1}<br/>{2}</strong></span><br /></p>
    </div>
    """.format(begin_txt, var, warning)


def info_panel(text, var='', id_var='', color_class='w3-sand'):
    # to print general info do not send var neither id_var
    # Newly created variant:
    c = 'c.'
    if re.search(r'N[MR]_', var):
        c = ''
    link = ''
    if var != '':
        link = """
        <a href="{0}" target="_blank" title="Go to the variant page">{1}{2}</a>
        """.format(
                    url_for('api.variant', variant_id=id_var, caller='browser'), c, var
                )
    return """
    <div class="w3-margin w3-panel {0} w3-leftbar w3-display-container">\
        <span class="w3-button w3-ripple w3-display-topright w3-large" onclick="this.parentElement.style.display=\'none\'">X</span>
        <p><span><strong>{1}{2}<br/></strong></span><br /></p>
    </div>
    """.format(color_class, text, link)


def test_vv_api_url(vv_api_hello_url, vv_api_url):
    checked_vv_api_hello_url = validate_url(vv_api_hello_url)
    checked_vv_api_url = validate_url(vv_api_url)
    vv_header = api_agent
    vv_header['Authorization'] = 'Bearer {0}'.format(get_vv_token())
    if checked_vv_api_hello_url and \
            checked_vv_api_url:
        try:
            hello = json.loads(
                http.request(
                    'GET',
                    vv_api_hello_url,
                    headers=vv_header,
                    timeout=urllib3.Timeout(connect=10, read=60)
                ).data.decode('utf-8')
            )
            if hello['status'] == "hello_world":
                return vv_api_url
            else:
                raise Exception
        except Exception:
            return None
    return None


def get_vv_api_url(caller='browser'):
     # variant validator rest selection
    # browser => dedicated internal server, backup, api dedicated internal server, backup, english server
    # api => dedicated internal server, backup, browser dedicated internal server, backup, english server
    if caller == 'browser':
        checked_url = test_vv_api_url(
            '{0}{1}'.format(urls['rest_vv_browser']['1'], urls['rest_vv_hello_str']),
            urls['rest_vv_browser']['1']
        )
        if checked_url:
            return checked_url
        else:
            checked_url = test_vv_api_url(
                '{0}{1}'.format(urls['rest_vv_browser']['2'], urls['rest_vv_hello_str']),
                urls['rest_vv_browser']['2']
            )
        if checked_url:
            return checked_url
        else:
            checked_url = test_vv_api_url(
                '{0}{1}'.format(urls['rest_vv_browser']['3'], urls['rest_vv_hello_str']),
                urls['rest_vv_browser']['3']
            )
            return checked_url        
    else:
        # the other way around
        checked_url = test_vv_api_url(
                '{0}{1}'.format(urls['rest_vv_api']['1'], urls['rest_vv_hello_str']),
                urls['rest_vv_api']['1']
        )
        if checked_url:
            return checked_url
        else:
            checked_url = test_vv_api_url(
                '{0}{1}'.format(urls['rest_vv_api']['2'], urls['rest_vv_hello_str']),
                urls['rest_vv_api']['2']
            )
            if checked_url:
                return checked_url
            else:
                checked_url = test_vv_api_url(
                    '{0}{1}'.format(urls['rest_vv_api']['3'], urls['rest_vv_hello_str']),
                    urls['rest_vv_api']['3']
                )
            if checked_url:
                return checked_url
            else:
                send_error_email(
                prepare_email_html(
                    'MobiDetails VariantValidator error',
                    '<p>VariantValidator looks down!!<br /> - from {0}</p>'
                    .format(
                        os.path.basename(__file__)
                    )
                ),
                '[MobiDetails - VariantValidator Error]'
            )
    return None


def vv_internal_server_error(caller, vv_data, vv_key_var):
    if 'message' in vv_data and vv_data['message'] == 'Internal Server Error':
        if caller == 'browser':
            send_error_email(
                prepare_email_html(
                    'MobiDetails error',
                    """
                    <p>VariantValidator returned an Internal Server Error for {0} no Flag in json response</p>
                    """.format(vv_key_var)
                ),
                '[MobiDetails - VariantValidator Error]'
            )
            return danger_panel(
                vv_key_var,
                """
                VariantValidator returned an Internal Server Error. Sorry for the inconvenience. Please retry later.
                """
            )
        elif caller == 'cli':
            return {'mobidetails_error': 'VariantValidator returned an Internal Server Error for {0}'.format(vv_key_var)}
    return 'vv_ok'


def create_var_vv(
        vv_key_var, gene, acc_no, new_variant,
        original_variant, vv_data, caller, db, g):
    # WARNING GENIC VERSION ONLY
    vf_d = {}
    # deal with various warnings
    # docker up?
    if caller == 'browser':
        print('Creating variant: {0} - {1}'.format(gene, original_variant))
    vv_error = vv_internal_server_error(caller, vv_data, vv_key_var)
    if vv_error != 'vv_ok':
        return vv_error
    if 'flag' not in vv_data:
        if caller == 'browser':
            send_error_email(
                prepare_email_html(
                    'MobiDetails error',
                    """
                    <p>VariantValidator looks down!! no Flag in json response</p>
                    """
                ),
                '[MobiDetails - VariantValidator Error]'
            )
            return danger_panel(
                vv_key_var,
                """
                VariantValidator looks down!! Sorry for the inconvenience. Please retry later.
                """
            )
        elif caller == 'cli':
            return {'mobidetails_error': 'VariantValidator looks down'}
    elif vv_data['flag'] is None:
        if caller == 'browser':
            return danger_panel(
                vv_key_var,
                """
                VariantValidator could not process your variant, please check carefully your nomenclature!
                Of course this may also come from the gene and not from you!
                """
            )
        elif caller == 'cli':
            return {
                'mobidetails_error':
                """
                No flag in VariantValidator answer. Please check your variant.
                """
            }
    elif re.search('Major error', vv_data['flag']):
        if caller == 'browser':
            send_error_email(
                prepare_email_html(
                    'MobiDetails error',
                    """
                    <p>A major validation error has occurred in VariantValidator.</p>
                    """
                ),
                '[MobiDetails - VariantValidator Error]'
            )
            return danger_panel(
                vv_key_var,
                """
                A major validation error has occurred in VariantValidator. VV Admin have been made aware of the issue.
                Sorry for the inconvenience. Please retry later.
                """
            )
        elif caller == 'cli':
            return {
                'mobidetails_error':
                'A major validation error has occurred in VariantValidator'
            }
    # print(vv_data['flag'])
    curs = db.cursor(cursor_factory=psycopg2.extras.DictCursor)
    if 'validation_warning_1' in vv_data:
        first_level_key = 'validation_warning_1'
    if vv_key_var in vv_data:
        first_level_key = vv_key_var

    if vv_data['flag'] == 'intergenic':
        first_level_key = 'intergenic_variant_1'
    else:
        for key in vv_data:
            # if vv modified the nomenclature
            if re.search('{}'.format(acc_no), key) and \
                    vv_data[key]['submitted_variant'] == vv_key_var:
                vv_key_var = key
                var_obj = re.search(r':[cn]\.(.+)$', key)
                vf_d['c_name'] = var_obj.group(1)
                first_level_key = key
                break
    try:
        print('First level key: {}'.format(first_level_key))
    except UnboundLocalError as e:
        if caller == 'browser':
            send_error_email(
                prepare_email_html(
                    'MobiDetails error',
                    """
                    <p>Insertion failed for variant hg38 for {0} with args: {1}.
                    <br />The unknown error arised again.</p><p>{2}</p>
                    """.format(
                        vv_key_var,
                        e.args,
                        vv_data
                    )
                ),
                '[MobiDetails - MD variant creation Error]'
            )
            return danger_panel(
                vv_key_var,
                """
                An unknown error has been caught during variant creation with VariantValidator.<br />
                It may work if you try again.<br />I am aware of this bug and actively tracking it.
                """
            )
        elif caller == 'cli':
            return {
                'mobidetails_error':
                """
                An unknown error has been caught during variant creation with VariantValidator.
                It is possible that it works if you try again: {0}-{1}
                """.format(acc_no, gene)}
    if 'validation_warnings' in vv_data[first_level_key]:
        for warning in vv_data[first_level_key]['validation_warnings']:
            # print(vv_data[first_level_key])
            # print(warning)
            variant_regexp = regexp['variant']
            if re.search(r'automapped to NC_0000', warning):
                continue
            elif re.search(r'Trailing digits are not permitted in HGVS variant descriptions', warning):
                continue
            elif re.search(r'Refer to http://varnomen.hgvs.org/recommendations/DNA/variant/', warning):
                continue
            elif re.search(
                    rf'automapped to {acc_no}:[cn]\.{variant_regexp}',
                    warning):
                match_obj = re.search(
                    rf'automapped to {acc_no}:([cn]\.{variant_regexp})',
                    warning
                )
                if match_obj:
                    return_text = "VariantValidator reports that your variant should be {0} instead of {1}".format(
                        match_obj.group(1), original_variant
                    )
                    if caller == 'browser':
                        return danger_panel(vv_key_var, return_text)
                    elif caller == 'cli':
                        return {'mobidetails_error': '{}'.format(return_text)}
                else:
                    danger_panel(vv_key_var, warning)
            elif re.search('normalized', warning):
                match_obj = re.search(
                    rf'normalized to ({acc_no}:[cn]\..+)',
                    warning
                )
                if match_obj and \
                        match_obj.group(1) == vv_key_var:
                    next
                elif caller == 'browser':
                    return danger_panel(vv_key_var, warning)
                elif caller == 'cli':
                    return {'mobidetails_error': '{}'.format(warning)}
            elif re.search('A more recent version of', warning) or \
                    re.search('LRG_', warning) or \
                    re.search('Whitespace', warning):
                next
            elif re.search(r'is not HGVS-compliant: Instead', warning):
                match_obj = re.search(r'^(.+is not HGVS-compliant)', warning)
                message = warning
                if match_obj:
                    message = "{0}. Your variant is not located inside the gene genomic boundaries, therefore MD cannot treat it.".format(match_obj.group(1))
                if caller == 'browser':
                    return danger_panel(vv_key_var, message)
                elif caller == 'cli':
                    return {'mobidetails_error': '{}'.format(message)}
            else:
                if 'Removing redundant reference bases from variant description' in warning:
                    continue
                if 'cannot be mapped directly to genome build' in warning:
                    # test whether we still have mapping onto
                    ncbi_chrom_regexp = regexp['ncbi_chrom']
                    if 'primary_assembly_loci' in vv_data[vv_key_var]\
                        and \
                        'hg38' in \
                        vv_data[vv_key_var]['primary_assembly_loci'] \
                        and \
                        'hgvs_genomic_description' in \
                        vv_data[vv_key_var]['primary_assembly_loci']['hg38'] \
                        and \
                        re.search(
                            rf'{ncbi_chrom_regexp}:g\.(.+)$',
                            vv_data[vv_key_var]['primary_assembly_loci']['hg38']['hgvs_genomic_description']
                            ):
                        # we have a correct mapping
                        # print('going out')
                        break
                if caller == 'browser':
                    if len(
                        vv_data[first_level_key]['validation_warnings']
                    ) > 1:
                        return danger_panel(
                            vv_key_var,
                            '<br />'.join(
                                vv_data[first_level_key]['validation_warnings']
                            )
                        )
                    else:
                        return danger_panel(vv_key_var, warning)
                elif caller == 'cli':
                    if len(
                        vv_data[first_level_key]['validation_warnings']
                    ) > 1:
                        return {
                            'mobidetails_error':
                            ' '.join(
                                vv_data[first_level_key]['validation_warnings']
                            )
                        }
                    else:
                        return {'mobidetails_error':  '{}'.format(warning)}
    vv_variant_data_check = check_vv_variant_data(vv_key_var, vv_data)
    if vv_variant_data_check is not True:
        if caller == 'browser':
            vv_warning = return_vv_validation_warnings(vv_data)
            if vv_warning == '':
                send_error_email(
                    prepare_email_html(
                        'MobiDetails error',
                        """
                        <p>VV check failed for variant {0} with args: {1} {2}.
                        """.format(
                            vv_key_var,
                            vv_data,
                            vv_variant_data_check
                        )
                    ),
                    '[MobiDetails - MD variant creation Error: VV check]'
                )
                return danger_panel(
                    vv_key_var,
                    """
                    VariantValidator did not return a valid value for this variant. An admin has been warned. {0}
                    """.format(vv_variant_data_check)
                )
            else:
                return danger_panel(
                    vv_key_var,
                    """
                    VariantValidator did not return a valid value for this variant: {0}
                    """.format(vv_warning)
                )
        elif caller == 'cli':
            return {
                'mobidetails_error': "VariantValidator did not return a valid value for the variant {0} {1}".format(vv_key_var, vv_variant_data_check)}
    genome = 'hg38'
    # hg38
    try:
        hg38_d = get_genomic_values('hg38', vv_data, vv_key_var)
        if 'mobidetails_error' in hg38_d:
            if caller == 'browser':
                return danger_panel(
                    'MobiDetails error',
                    hg38_d['mobidetails_error']
                )
            elif caller == 'cli':
                return hg38_d
    except Exception:
        # should not occur anymore but kept for safety
        error_text = "Transcript {0} for gene {1} does not seem to map correctly to hg38. MobiDetails requires proper mapping on hg38. It is therefore impossible to create a variant.".format(acc_no, gene)
        if caller == 'browser':
            return danger_panel(
                vv_key_var,
                error_text
            )
        elif caller == 'cli':
            return {'mobidetails_error':  error_text}
    if not hg38_d:
        error_text = "Transcript {0} for gene {1} does not seem to map correctly to hg38. MobiDetails requires proper mapping on hg38. It is therefore impossible to create a variant.".format(acc_no, gene)
        if caller == 'browser':
            return danger_panel(
                vv_key_var,
                error_text
            )
        elif caller == 'cli':
            return {'mobidetails_error':  error_text}
    # check again if variant exist for this transcript
    curs.execute(
        """
        SELECT id, c_name AS nm
        FROM variant_feature
        WHERE c_name = %s
            AND refseq = %s
        """,
        (re.sub(r'^[cn]\.', '', new_variant), acc_no)
        # (new_variant.replace("c.", ""), acc_no)
    )
    res = curs.fetchone()
    if res is not None:
        # now returns only id
        return res['id']
    try:
        hg19_d = get_genomic_values('hg19', vv_data, vv_key_var)
        if 'mobidetails_error' in hg19_d:
            # should not happen, kept for safety
            if caller == 'browser':
                return danger_panel(
                    'MobiDetails error',
                    hg19_d['mobidetails_error']
                )
            elif caller == 'cli':
                return hg19_d
    except Exception:
        hg19_d = None
    positions = compute_start_end_pos(hg38_d['g_name'])
    if positions[0] == '-1':
        error_text = """
        The wild-type nucleotide is discordant between the RefSeq transcript and the human genome.
        It may occur with frequent variants.
        As the genome reference would be equal to the variant nucleotide ({0}), it is therefore impossible to generate correct annotations.
        """.format(hg38_d['g_name'])
        if caller == 'browser':
            return danger_panel(
                vv_key_var,
                error_text
            )
        elif caller == 'cli':
            return {'mobidetails_error': error_text}
    if 'c_name' not in vf_d:
        var_obj = re.search(r'^[cn]?\.?(.+)$', new_variant)
        vf_d['c_name'] = var_obj.group(1)
    # dna_type
    if re.search('>', vf_d['c_name']):
        vf_d['dna_type'] = 'substitution'
        vf_d['variant_size'] = 1
    elif re.search(r'del.*ins', vf_d['c_name']):
        vf_d['dna_type'] = 'indel'
    elif re.search('dup', vf_d['c_name']):
        vf_d['dna_type'] = 'duplication'
    elif re.search('ins', vf_d['c_name']):
        vf_d['dna_type'] = 'insertion'
    elif re.search('del', vf_d['c_name']):
        vf_d['dna_type'] = 'deletion'
    elif re.search('inv', vf_d['c_name']):
        vf_d['dna_type'] = 'inversion'
    elif re.search('=', vf_d['c_name']):
        error_text = """
        Reference should not be equal to alternative to define a variant.
        """
        if caller == 'browser':
            return danger_panel(
                vv_key_var,
                error_text
            )
        elif caller == 'cli':
            return {'mobidetails_error': error_text}
    else:
        error_text = 'No proper DNA type found for the variant.'
        if caller == 'browser':
            return danger_panel(
                vv_key_var,
                error_text
            )
        elif caller == 'cli':
            return {'mobidetails_error':error_text}
    if 'variant_size' not in vf_d:
        if not re.search('_', vf_d['c_name']):
            # one bp del or dup
            vf_d['variant_size'] = 1
        else:
            vf_d['variant_size'] = int(positions[1]) - int(positions[0]) + 1

    # we need strand later
    curs.execute(
        """
        SELECT strand
        FROM gene
        WHERE gene_symbol = %s
            AND refseq = %s
        """,
        (gene, acc_no)
    )
    res_strand = curs.fetchone()
    if res_strand is None:
        error_text = """
        No strand for gene {}, impossible to create a variant, please contact us
        """.format(gene)
        if caller == 'browser':
            return danger_panel(
                vv_key_var,
                error_text
            )
        elif caller == 'cli':
            return {'mobidetails_error': error_text}

    # p_name
    p_obj = re.search(
        r':p\.\((.+)\)$',
        vv_data[vv_key_var]['hgvs_predicted_protein_consequence']['tlr']
    )
    if p_obj:
        vf_d['p_name'] = p_obj.group(1)
        if re.search(r'Ter$', vf_d['p_name']):
            vf_d['prot_type'] = 'nonsense'
        elif re.search(r'fsTer\d+', vf_d['p_name']) or \
                re.search('fsTer\?', vf_d["p_name"]):
            vf_d['prot_type'] = 'frameshift'
        elif re.search(r'\w{3}\d+=', vf_d['p_name']):
            vf_d['prot_type'] = 'silent'
        elif re.search(r'^\?$', vf_d['p_name']):
            vf_d['prot_type'] = 'unknown'
        elif re.search(r'^Met1\?$', vf_d['p_name']):
            vf_d['prot_type'] = 'start codon'
        elif re.search(r'ext', vf_d['p_name']):
            vf_d['prot_type'] = 'stop codon'
        elif re.search(r'_\w{3}\d+del', vf_d['p_name']) or \
                re.search(r'^\w{3}\d+del', vf_d['p_name']):
            vf_d['prot_type'] = 'inframe deletion'
        elif re.search(r'_\w{3}\d+dup', vf_d['p_name']) or \
                re.search(r'^\w{3}\d+dup', vf_d['p_name']):
            vf_d['prot_type'] = 'inframe duplication'
        elif re.search(r'_\w{3}\d+ins', vf_d['p_name']):
            vf_d['prot_type'] = 'inframe insertion'
        else:
            var_obj = re.search(r'^(\w{3})\d+(\w{3})$', vf_d['p_name'])
            if var_obj and \
                    var_obj.group(1) != var_obj.group(2):
                vf_d['prot_type'] = 'missense'
            else:
                vf_d['prot_type'] = 'unknown'
    elif re.search(r'^n\.', new_variant):
        vf_d['p_name'] = 'NULL'
        vf_d['prot_type'] = 'no protein'
    else:
        vf_d['p_name'] = '?'
        vf_d['prot_type'] = 'unknown'

    # deal with +1,+2 etc
    vf_d['rna_type'] = 'neutral inferred'
    if re.search(r'\d+[\+-][12][^\d]', vf_d['c_name']):
        vf_d['rna_type'] = 'altered inferred'
    # exons pos, etc - based on hg38
    # VV2 here we basically get "variant_exonic_positions"
    # we need the NCBI hg38 chrom
    # "NC_000004.12": {
    #     "end_exon": "21",
    #     "start_exon": "20i"
    # },
    ncbi_chr = get_ncbi_chr_name(db, 'chr{}'.format(hg38_d['chr']), genome)
    if ncbi_chr[0] not in vv_data[vv_key_var]['variant_exonic_positions']:
        # error
        if caller == 'browser':
            send_error_email(
                prepare_email_html(
                    'MobiDetails error',
                    """
                    <p>Insertion failed for variant features for {0} with args no chr:
                    {1}</p>
                    """.format(
                        vv_key_var,
                        ncbi_chr[0]
                    )
                ),
                '[MobiDetails - MD variant creation Error]'
            )
            return danger_panel(
                'MobiDetails error {}'.format(vv_key_var),
                """
                Sorry, an issue occured with the variant mapping. An admin has been warned.
                """
            )
        elif caller == 'cli':
            return {
                'mobidetails_error':
                """
                Sorry, an issue occured with the variant mapping for {}.
                """.format(vv_key_var)
            }

    vf_d['start_segment_type'] = get_segment_type_from_vv(vv_data[vv_key_var]['variant_exonic_positions'][ncbi_chr[0]]['start_exon'])
    vf_d['start_segment_number'] = get_segment_number_from_vv(vv_data[vv_key_var]['variant_exonic_positions'][ncbi_chr[0]]['start_exon'])
    vf_d['end_segment_type'] = get_segment_type_from_vv(vv_data[vv_key_var]['variant_exonic_positions'][ncbi_chr[0]]['end_exon'])
    vf_d['end_segment_number'] = get_segment_number_from_vv(vv_data[vv_key_var]['variant_exonic_positions'][ncbi_chr[0]]['end_exon'])
    if vf_d['start_segment_type'] == 'segment_type_error' or \
            vf_d['end_segment_type'] == 'segment_type_error' or \
            vf_d['start_segment_number'] == 'segment_number_error' or \
            vf_d['end_segment_number'] == 'segment_number_error':
        if caller == 'browser':
            send_error_email(
                prepare_email_html(
                    'MobiDetails error',
                    """
                    <p>Insertion failed for variant features for {0} with args start_segment_type:
                    {1}-end_segment_type:{2}-start_segment_number:{3}-end_segment_number:{4}</p>
                    """.format(
                        vv_key_var,
                        vf_d['start_segment_type'],
                        vf_d['end_segment_type'],
                        vf_d['start_segment_number'],
                        vf_d['end_segment_number']
                    )
                ),
                '[MobiDetails - MD variant creation Error]'
            )
            return danger_panel(
                'MobiDetails error {}'.format(vv_key_var),
                """
                Sorry, an issue occured with the variant position and intron/exon definition. An admin has been warned
                """
            )
        elif caller == 'cli':
            return {
                'mobidetails_error':
                """
                Sorry, an issue occured with the variant position and intron/exon definition for {}
                """.format(vv_key_var)
            }
    if positions[0] != positions[1]:
        # get IVS name
        if vf_d['start_segment_type'] == 'intron':
            ivs_obj = re.search(
                r'^\d+([\+-]\d+)_\d+([\+-]\d+)(.+)$',
                vf_d['c_name']
            )
            if ivs_obj:
                vf_d['ivs_name'] = 'IVS{0}{1}_IVS{2}{3}{4}'.format(
                    vf_d['start_segment_number'],
                    ivs_obj.group(1),
                    vf_d['end_segment_number'],
                    ivs_obj.group(2),
                    ivs_obj.group(3)
                )
            else:
                ivs_obj = re.search(
                    r'^\d+([\+-]\d+)_(\d+)([^\+-].+)$',
                    vf_d['c_name']
                )
                if ivs_obj:
                    vf_d['ivs_name'] = 'IVS{0}{1}_{2}{3}'.format(
                        vf_d['start_segment_number'],
                        ivs_obj.group(1),
                        ivs_obj.group(2),
                        ivs_obj.group(3)
                    )
                else:
                    ivs_obj = re.search(
                        r'^(\d+)_\d+([\+-]\d+)(.+)$',
                        vf_d['c_name']
                    )
                    if ivs_obj:
                        vf_d['ivs_name'] = '{0}_IVS{1}{2}{3}'.format(
                            ivs_obj.group(1), vf_d['end_segment_number'],
                            ivs_obj.group(2), ivs_obj.group(3)
                        )
    else:
        # substitutions
        if vf_d['start_segment_type'] == 'intron':
            ivs_obj = re.search(r'^[\*-]?\d+([\+-]\d+)(.+)$', vf_d['c_name'])
            if ivs_obj:
                vf_d['ivs_name'] = 'IVS{0}{1}{2}'.format(
                    vf_d['start_segment_number'],
                    ivs_obj.group(1),
                    ivs_obj.group(2)
                )
            else:
                send_error_email(
                    prepare_email_html(
                        'MobiDetails error',
                        """
                        <p>Issue with gene segments definition {0} in md_utilities create_var_vv</p>
                        """.format(vv_key_var)
                    ),
                    '[MobiDetails - MD variant creation Error]'
                )
    if 'ivs_name' not in vf_d:
        vf_d['ivs_name'] = 'NULL'
    # ncbi_chr = get_ncbi_chr_name(db, 'chr{}'.format(hg38_d['chr']), genome)
    hg38_d['chr'] = ncbi_chr[0]
    record = get_value_from_tabix_file(
        'dbsnp', local_files['dbsnp']['abs_path'], hg38_d, vf_d
    )
    reg_chr = get_common_chr_name(db, ncbi_chr[0])
    hg38_d['chr'] = reg_chr[0]
    if isinstance(record, str):
        vf_d['dbsnp_id'] = 'NULL'
    else:
        match_object = re.search(r'RS=(\d+);', record[7])
        if match_object:
            pos_ref_list = re.split(',', record[3])
            pos_alt_list = re.split(',', record[4])
            if hg38_d['pos_ref'] in pos_ref_list and \
                    hg38_d['pos_alt'] in pos_alt_list:
                vf_d['dbsnp_id'] = match_object.group(1)
        # print(record[7])
    # get wt sequence using twobitreader module
    # 0-based
    if vf_d['variant_size'] < 50:
        x = int(positions[0])-26
        y = int(positions[1])+25
        # startbugfix david 20210216
        # del/dups on strand - could get bad sequences
        if res_strand['strand'] == '-' and \
            (vf_d['dna_type'] == 'indel' or
                vf_d['dna_type'] == 'deletion' or
                vf_d['dna_type'] == 'duplication'):
            pos_vcf = int(
                vv_data[vv_key_var]['primary_assembly_loci']
                [genome]['vcf']['pos']
            )
            if vf_d['dna_type'] == 'indel':
                pos_vcf -= 1
            x = pos_vcf - 25
            y = pos_vcf + int(vf_d['variant_size']) + 25
        # endbugfix
        genome_fasta = twobitreader.TwoBitFile(
            '{}.2bit'.format(
                local_files['human_genome_{}'.format(genome)]['abs_path']
            )
        )
        current_chrom = genome_fasta['chr{}'.format(hg38_d['chr'])]
        seq_slice = current_chrom[x:y].upper()
        # seq2 = current_chrom[int(positions[0])+1:int(positions[0])+2]
        # return seq2
        if res_strand['strand'] == '-':
            seq_slice = reverse_complement(seq_slice).upper()
        marker = 25 if vf_d['dna_type'] != 'insertion' else 26
        begin = seq_slice[:marker]
        middle = seq_slice[marker:len(seq_slice)-marker]
        end = seq_slice[-marker:]
        # substitutions
        if vf_d['dna_type'] == 'substitution':
            vf_d['wt_seq'] = "{0} {1} {2}".format(begin, middle, end)
            mt_obj = re.search(r'>([ATGC])$', vf_d['c_name'])
            vf_d['mt_seq'] = "{0} {1} {2}".format(begin, mt_obj.group(1), end)
        elif vf_d['dna_type'] == 'inversion':
            vf_d['wt_seq'] = "{0} {1} {2}".format(begin, middle, end)
            vf_d['mt_seq'] = "{0} {1} {2}".format(
                begin, reverse_complement(middle), end
            )
        elif vf_d['dna_type'] == 'indel':
            ins_obj = re.search(r'delins([ATGC]+)', vf_d['c_name'])
            exp_size = abs(len(middle)-len(ins_obj.group(1)))
            exp = ''
            for i in range(0, exp_size):
                exp += '-'
            if len(middle) > len(ins_obj.group(1)):
                vf_d['wt_seq'] = "{0} {1} {2}".format(begin, middle, end)
                vf_d['mt_seq'] = "{0} {1}{2} {3}".format(
                    begin, ins_obj.group(1), exp, end
                )
            else:
                vf_d['wt_seq'] = "{0} {1}{2} {3}".format(
                    begin, middle, exp, end
                )
                vf_d['mt_seq'] = "{0} {1} {2}".format(
                    begin, ins_obj.group(1), end
                )
        elif vf_d['dna_type'] == 'insertion':
            ins_obj = re.search(r'ins([ATGC]+)', vf_d['c_name'])
            exp = ''
            for i in range(0, len(ins_obj.group(1))):
                exp += '-'
            vf_d['wt_seq'] = "{0} {1} {2}".format(begin, exp, end)
            vf_d['mt_seq'] = "{0} {1} {2}".format(begin, ins_obj.group(1), end)
        elif vf_d['dna_type'] == 'deletion':
            vf_d['wt_seq'] = "{0} {1} {2}".format(begin, middle, end)
            exp = ''
            for i in range(0, vf_d['variant_size']):
                exp += '-'
            vf_d['mt_seq'] = "{0} {1} {2}".format(begin, exp, end)
        elif vf_d['dna_type'] == 'duplication':
            exp = ''
            for i in range(0, vf_d['variant_size']):
                exp += '-'
            vf_d['wt_seq'] = "{0} {1}{2} {3}".format(begin, middle, exp, end)
            vf_d['mt_seq'] = "{0} {1}{1} {2}".format(begin, middle, end)
    mobiuser = 'mobidetails'
    if caller == 'browser':
        if g.user is not None:
            mobiuser = g.user['username']
        vf_d['creation_user'] = get_user_id(mobiuser, db)
    elif caller == 'cli':
        vf_d['creation_user'] = g.user['id']

    today = datetime.datetime.now()
    vf_d['creation_date'] = '{0}-{1}-{2}'.format(
        today.strftime("%Y"), today.strftime("%m"), today.strftime("%d")
    )

    s = ", "
    # attributes =
    t = "', '"
    vf_d['gene_symbol'] = gene
    vf_d['refseq'] = acc_no
    insert_variant_feature = """
        INSERT INTO variant_feature ({0})
        VALUES ('{1}')
        RETURNING id
    """.format(
        s.join(vf_d.keys()),
        t.join(map(str, vf_d.values()))
    ).replace("'NULL'", "NULL")
    vf_id = None
    try:
        curs.execute(insert_variant_feature)
        vf_id = curs.fetchone()[0]
    except Exception as e:
        if caller == 'browser':
            send_error_email(
                prepare_email_html(
                    'MobiDetails error',
                    """
                    <p>Insertion failed for variant features for {0} with args {1}, {2}</p>
                    """.format(vv_key_var, e.args, insert_variant_feature)
                ),
                '[MobiDetails - MD variant creation Error]'
            )
            return danger_panel(
                'MobiDetails error {}'.format(vv_key_var),
                """
                Sorry, an issue occured with variant features. An admin has been warned
                """
            )
        elif caller == 'cli':
            return {
                'mobidetails_error':
                """
                Impossible to insert variant_features for {}
                """.format(vv_key_var)
            }
    insert_variant_38 = """
        INSERT INTO variant (feature_id, {0})
        VALUES ('{1}', '{2}')
    """.format(
        s.join(hg38_d.keys()),
        vf_id,
        t.join(map(str, hg38_d.values()))
    )
    try:
        curs.execute(insert_variant_38)
    except Exception as e:
        if caller == 'browser':
            send_error_email(
                prepare_email_html(
                    'MobiDetails error',
                    """
                    <p>Insertion failed for variant hg38 for {0} with args: {1}, {2}</p>
                    """.format(vv_key_var, e.args, insert_variant_38)
                ),
                '[MobiDetails - MD variant creation Error]'
            )
            return danger_panel(
                'MobiDetails error {}'.format(vv_key_var),
                """
                Sorry, an issue occured with variant mapping in hg38. An admin has been warned
                """
            )
        elif caller == 'cli':
            return {
                'mobidetails_error':
                """
                Impossible to insert variant (hg38) for {}
                """.format(vv_key_var)
            }
    if hg19_d:
        insert_variant_19 = """
            INSERT INTO variant (feature_id, {0})
            VALUES ('{1}', '{2}')
        """.format(
            s.join(hg19_d.keys()),
            vf_id,
            t.join(map(str, hg19_d.values()))
        )
        try:
            curs.execute(insert_variant_19)
        except Exception as e:
            if caller == 'browser':
                send_error_email(
                    prepare_email_html(
                        'MobiDetails error',
                        """
                        <p>Insertion failed for variant hg19 for {0} with args {1}, {2}</p>
                        """.format(vv_key_var, e.args, insert_variant_19)
                    ),
                    '[MobiDetails - MD variant creation Error]'
                )
                return danger_panel(
                    'MobiDetails error {}'.format(vv_key_var),
                    """Sorry, an issue occured with variant mapping in hg19. An admin has been warned"""
                )
            elif caller == 'cli':
                return {
                    'mobidetails_error':
                    """Impossible to insert variant (hg19) for {}""".format(vv_key_var)}
    # check users options and add the variant to the clinvar watch list if needed
    if vf_id and \
            g.user:
        curs.execute(
            """
            SELECT auto_add2clinvar_check
            FROM mobiuser
            WHERE id = %s
                AND clinvar_check = 't'
            """,
            (g.user['id'],)
        )
        auto_clinvar = curs.fetchone()
        if auto_clinvar and \
                auto_clinvar['auto_add2clinvar_check'] is True:
            # add the variant to the user's list
            curs.execute(
                """
                INSERT INTO mobiuser_favourite (mobiuser_id, feature_id, type)
                VALUES (%s, %s, 2)
                """,
                (g.user['id'], vf_id)
            )
    db.commit()
    return vf_id

# duplicate in order to avoid concurrency between create and create_vcf_str
# now accepts INTERGENIC VARIANTS

def create_var_vv_vcf_str(
        vv_key_var, gene, acc_no, new_variant,
        original_variant, vv_data, caller, db, g):
    vf_d = {}
    # deal with various warnings
    # docker up?
    if caller == 'browser':
        print('Creating variant: {0} - {1}'.format(gene, original_variant))
    vv_error = vv_internal_server_error(caller, vv_data, vv_key_var)
    if vv_error != 'vv_ok':
        return vv_error
    if 'flag' not in vv_data:
        if caller == 'browser':
            send_error_email(
                prepare_email_html(
                    'MobiDetails error',
                    """
                    <p>VariantValidator looks down!! no Flag in json response</p>
                    """
                ),
                '[MobiDetails - VariantValidator Error]'
            )
            return danger_panel(
                vv_key_var,
                """
                VariantValidator looks down!! Sorry for the inconvenience. Please retry later.
                """
            )
        elif caller == 'cli':
            return {'mobidetails_error': 'VariantValidator looks down'}
    elif vv_data['flag'] is None:
        if caller == 'browser':
            return danger_panel(
                vv_key_var,
                """
                VariantValidator could not process your variant, please check carefully your nomenclature!
                Of course this may also come from the gene and not from you!
                """
            )
        elif caller == 'cli':
            return {
                'mobidetails_error':
                """
                No flag in VariantValidator answer. Please check your variant.
                """
            }
    elif re.search('Major error', vv_data['flag']):
        if caller == 'browser':
            send_error_email(
                prepare_email_html(
                    'MobiDetails error',
                    """
                    <p>A major validation error has occurred in VariantValidator.</p>
                    """
                ),
                '[MobiDetails - VariantValidator Error]'
            )
            return danger_panel(
                vv_key_var,
                """
                A major validation error has occurred in VariantValidator. VV Admin have been made aware of the issue.
                Sorry for the inconvenience. Please retry later.
                """
            )
        elif caller == 'cli':
            return {
                'mobidetails_error':
                'A major validation error has occurred in VariantValidator'
            }
    curs = db.cursor(cursor_factory=psycopg2.extras.DictCursor)
    if 'validation_warning_1' in vv_data:
        first_level_key = 'validation_warning_1'
    if vv_key_var in vv_data:
        first_level_key = vv_key_var

    if vv_data['flag'] == 'intergenic':
        first_level_key = 'intergenic_variant_1'
    else:
        for key in vv_data:
            # if vv modified the nomenclature
            if re.search('{}'.format(acc_no), key) and \
                    vv_data[key]['submitted_variant'] == vv_key_var:
                vv_key_var = key
                var_obj = re.search(r':[cn]\.(.+)$', key)
                vf_d['c_name'] = var_obj.group(1)
                first_level_key = key
                break
    try:
        print('First level key: {}'.format(first_level_key))
    except UnboundLocalError as e:
        if caller == 'browser':
            send_error_email(
                prepare_email_html(
                    'MobiDetails error',
                    """
                    <p>Insertion failed for variant hg38 for {0} with args: {1}.
                    <br />The unknown error arised again.</p><p>{2}</p>
                    """.format(
                        vv_key_var,
                        e.args,
                        vv_data
                    )
                ),
                '[MobiDetails - MD variant creation Error]'
            )
            return danger_panel(
                vv_key_var,
                """
                An unknown error has been caught during variant creation with VariantValidator.<br />
                It may work if you try again.<br />I am aware of this bug and actively tracking it.
                """
            )
        elif caller == 'cli':
            return {
                'mobidetails_error':
                """
                An unknown error has been caught during variant creation with VariantValidator.
                It is possible that it works if you try again: {0}-{1}
                """.format(acc_no, gene)}
    if 'validation_warnings' in vv_data[first_level_key]:
        for warning in vv_data[first_level_key]['validation_warnings']:
            # print(vv_data[first_level_key])
            # print(warning)
            variant_regexp = regexp['variant']
            # let intergenic continue
            if re.search(r'No transcripts found that fully overlap the described variation in the genomic sequence', warning) or \
                    re.search(r'No individual transcripts have been identified that fully overlap the described variation in the genomic sequence', warning):
                continue
            if re.search(r'automapped to NC_0000', warning):
                continue
            elif re.search(r'Trailing digits are not permitted in HGVS variant descriptions', warning):
                continue
            elif re.search(r'Refer to http://varnomen.hgvs.org/recommendations/DNA/variant/', warning):
                continue
            elif re.search(
                    rf'automapped to {acc_no}:[cn]\.{variant_regexp}',
                    warning):
                match_obj = re.search(
                    rf'automapped to {acc_no}:([cn]\.{variant_regexp})',
                    warning
                )
                if match_obj:
                    return_text = "VariantValidator reports that your variant should be {0} instead of {1}".format(
                        match_obj.group(1), original_variant
                    )
                    if caller == 'browser':
                        return danger_panel(vv_key_var, return_text)
                    elif caller == 'cli':
                        return {'mobidetails_error': '{}'.format(return_text)}
                else:
                    danger_panel(vv_key_var, warning)
            elif re.search('normalized', warning):
                match_obj = re.search(
                    rf'normalized to ({acc_no}:[cn]\..+)',
                    warning
                )
                if match_obj and \
                        match_obj.group(1) == vv_key_var:
                    next
                elif caller == 'browser':
                    return danger_panel(vv_key_var, warning)
                elif caller == 'cli':
                    return {'mobidetails_error': '{}'.format(warning)}
            elif re.search('A more recent version of', warning) or \
                    re.search('LRG_', warning) or \
                    re.search('Whitespace', warning):
                next
            elif re.search(r'is not HGVS-compliant: Instead', warning):
                match_obj = re.search(r'^(.+is not HGVS-compliant)', warning)
                message = warning
                if match_obj:
                    message = "{0}. Your variant is not located inside the gene genomic boundaries, therefore MD cannot treat it.".format(match_obj.group(1))
                if caller == 'browser':
                    return danger_panel(vv_key_var, message)
                elif caller == 'cli':
                    return {'mobidetails_error': '{}'.format(message)}
            else:
                if 'Removing redundant reference bases from variant description' in warning:
                    continue
                if 'cannot be mapped directly to genome build' in warning:
                    # test whether we still have mapping onto
                    ncbi_chrom_regexp = regexp['ncbi_chrom']
                    if 'primary_assembly_loci' in vv_data[vv_key_var]\
                        and \
                        'hg38' in \
                        vv_data[vv_key_var]['primary_assembly_loci'] \
                        and \
                        'hgvs_genomic_description' in \
                        vv_data[vv_key_var]['primary_assembly_loci']['hg38'] \
                        and \
                        re.search(
                            rf'{ncbi_chrom_regexp}:g\.(.+)$',
                            vv_data[vv_key_var]['primary_assembly_loci']['hg38']['hgvs_genomic_description']
                            ):
                        # we have a correct mapping
                        # print('going out')
                        break
                if caller == 'browser':
                    if len(
                        vv_data[first_level_key]['validation_warnings']
                    ) > 1:
                        return danger_panel(
                            vv_key_var,
                            '<br />'.join(
                                vv_data[first_level_key]['validation_warnings']
                            )
                        )
                    else:
                        return danger_panel(vv_key_var, warning)
                elif caller == 'cli':
                    if len(
                        vv_data[first_level_key]['validation_warnings']
                    ) > 1:
                        return {
                            'mobidetails_error':
                            ' '.join(
                                vv_data[first_level_key]['validation_warnings']
                            )
                        }
                    else:
                        return {'mobidetails_error':  '{}'.format(warning)}
    vv_variant_data_check = check_vv_variant_data(vv_key_var, vv_data)
    if vv_variant_data_check is not True:
        if caller == 'browser':
            vv_warning = return_vv_validation_warnings(vv_data)
            if vv_warning == '':
                send_error_email(
                    prepare_email_html(
                        'MobiDetails error',
                        """
                        <p>VV check failed for variant {0} with args: {1} {2}.
                        """.format(
                            vv_key_var,
                            vv_data,
                            vv_variant_data_check
                        )
                    ),
                    '[MobiDetails - MD variant creation Error: VV check]'
                )
                return danger_panel(
                    vv_key_var,
                    """
                    VariantValidator did not return a valid value for this variant. An admin has been warned. {0}
                    """.format(vv_variant_data_check)
                )
            else:
                return danger_panel(
                    vv_key_var,
                    """
                    VariantValidator did not return a valid value for this variant: {0}
                    """.format(vv_warning)
                )
        elif caller == 'cli':
            return {
                'mobidetails_error': "VariantValidator did not return a valid value for the variant {0} {1}".format(vv_key_var, vv_variant_data_check)}
    genome = 'hg38'
    # hg38
    try:
        hg38_d = get_genomic_values('hg38', vv_data, vv_key_var)
        if 'mobidetails_error' in hg38_d:
            if caller == 'browser':
                return danger_panel(
                    'MobiDetails error',
                    hg38_d['mobidetails_error']
                )
            elif caller == 'cli':
                return hg38_d
    except Exception:
        # should not occur anymore but kept for safety
        error_text = "Transcript {0} for gene {1} does not seem to map correctly to hg38. MobiDetails requires proper mapping on hg38. It is therefore impossible to create a variant.".format(acc_no, gene)
        if caller == 'browser':
            return danger_panel(
                vv_key_var,
                error_text
            )
        elif caller == 'cli':
            return {'mobidetails_error':  error_text}
    if not hg38_d:
        error_text = "Transcript {0} for gene {1} does not seem to map correctly to hg38. MobiDetails requires proper mapping on hg38. It is therefore impossible to create a variant.".format(acc_no, gene)
        if caller == 'browser':
            return danger_panel(
                vv_key_var,
                error_text
            )
        elif caller == 'cli':
            return {'mobidetails_error':  error_text}
    # check again if variant exist for this transcript
    if vv_key_var != 'intergenic_variant_1':
        curs.execute(
            """
            SELECT id, c_name AS nm
            FROM variant_feature
            WHERE c_name = %s
                AND refseq = %s
            """,
            (re.sub(r'^[cn]\.', '', new_variant), acc_no)
            # (new_variant.replace("c.", ""), acc_no)
        )
        res = curs.fetchone()
        if res is not None:
            # now returns only id
            return res['id']
    elif vv_key_var == 'intergenic_variant_1':
        # check if intergenic variant exists
        curs.execute(
            """
            SELECT feature_id
            FROM variant
            WHERE genome_version = %s
                AND chr = %s
                AND pos = %s
                AND pos_ref = %s
                AND pos_alt = %s
            """,
            (hg38_d['genome_version'], hg38_d['chr'], hg38_d['pos'], hg38_d['pos_ref'], hg38_d['pos_alt'])
        )
        res_inter = curs.fetchone()
        if res_inter is not None:
            return res_inter['feature_id']
    try:
        hg19_d = get_genomic_values('hg19', vv_data, vv_key_var)
        if 'mobidetails_error' in hg19_d:
            # should not happen, kept for safety
            if caller == 'browser':
                return danger_panel(
                    'MobiDetails error',
                    hg19_d['mobidetails_error']
                )
            elif caller == 'cli':
                return hg19_d
    except Exception:
        hg19_d = None
    positions = compute_start_end_pos(hg38_d['g_name'])
    if positions[0] == '-1':
        error_text = """
        The wild-type nucleotide is discordant between the RefSeq transcript and the human genome.
        It may occur with frequent variants.
        As the genome reference would be equal to the variant nucleotide ({0}), it is therefore impossible to generate correct annotations.
        """.format(hg38_d['g_name'])
        if caller == 'browser':
            return danger_panel(
                vv_key_var,
                error_text
            )
        elif caller == 'cli':
            return {'mobidetails_error': error_text}
    
    
    if 'c_name' not in vf_d and \
            vv_key_var != 'intergenic_variant_1':
        var_obj = re.search(r'^[cn]?\.?(.+)$', new_variant)
        vf_d['c_name'] = var_obj.group(1)
    # dna_type
    if re.search('>', hg38_d['g_name']):
        vf_d['dna_type'] = 'substitution'
        vf_d['variant_size'] = 1
    elif re.search(r'del.*ins', hg38_d['g_name']):
        vf_d['dna_type'] = 'indel'
    elif re.search('dup', hg38_d['g_name']):
        vf_d['dna_type'] = 'duplication'
    elif re.search('ins', hg38_d['g_name']):
        vf_d['dna_type'] = 'insertion'
    elif re.search('del', hg38_d['g_name']):
        vf_d['dna_type'] = 'deletion'
    elif re.search('inv', hg38_d['g_name']):
        vf_d['dna_type'] = 'inversion'
    elif re.search('=', hg38_d['g_name']):
        error_text = """
        Reference should not be equal to alternative to define a variant.
        """
        if caller == 'browser':
            return danger_panel(
                vv_key_var,
                error_text
            )
        elif caller == 'cli':
            return {'mobidetails_error': error_text}
    else:
        error_text = 'No proper DNA type found for the variant.'
        if caller == 'browser':
            return danger_panel(
                vv_key_var,
                error_text
            )
        elif caller == 'cli':
            return {'mobidetails_error':error_text}
    if 'variant_size' not in vf_d:
        if not re.search('_', hg38_d['g_name']):
            # one bp del or dup
            vf_d['variant_size'] = 1
        else:
            vf_d['variant_size'] = int(positions[1]) - int(positions[0]) + 1
    # genic variants only
    # we need strand later
    if vv_key_var != 'intergenic_variant_1':
        curs.execute(
            """
            SELECT strand
            FROM gene
            WHERE gene_symbol = %s
                AND refseq = %s
            """,
            (gene, acc_no)
        )
        res_strand = curs.fetchone()
        if res_strand is None:
            error_text = """
            No strand for gene {}, impossible to create a variant, please contact us
            """.format(gene)
            if caller == 'browser':
                return danger_panel(
                    vv_key_var,
                    error_text
                )
            elif caller == 'cli':
                return {'mobidetails_error': error_text}
    else:
        res_strand = {'strand': '+'}

    # p_name
    p_obj = re.search(
        r':p\.\((.+)\)$',
        vv_data[vv_key_var]['hgvs_predicted_protein_consequence']['tlr']
    )
    if p_obj:
        vf_d['p_name'] = p_obj.group(1)
        if re.search(r'Ter$', vf_d['p_name']):
            vf_d['prot_type'] = 'nonsense'
        elif re.search(r'fsTer\d+', vf_d['p_name']) or \
                re.search('fsTer\?', vf_d["p_name"]):
            vf_d['prot_type'] = 'frameshift'
        elif re.search(r'\w{3}\d+=', vf_d['p_name']):
            vf_d['prot_type'] = 'silent'
        elif re.search(r'^\?$', vf_d['p_name']):
            vf_d['prot_type'] = 'unknown'
        elif re.search(r'^Met1\?$', vf_d['p_name']):
            vf_d['prot_type'] = 'start codon'
        elif re.search(r'ext', vf_d['p_name']):
            vf_d['prot_type'] = 'stop codon'
        elif re.search(r'_\w{3}\d+del', vf_d['p_name']) or \
                re.search(r'^\w{3}\d+del', vf_d['p_name']):
            vf_d['prot_type'] = 'inframe deletion'
        elif re.search(r'_\w{3}\d+dup', vf_d['p_name']) or \
                re.search(r'^\w{3}\d+dup', vf_d['p_name']):
            vf_d['prot_type'] = 'inframe duplication'
        elif re.search(r'_\w{3}\d+ins', vf_d['p_name']):
            vf_d['prot_type'] = 'inframe insertion'
        else:
            var_obj = re.search(r'^(\w{3})\d+(\w{3})$', vf_d['p_name'])
            if var_obj and \
                    var_obj.group(1) != var_obj.group(2):
                vf_d['prot_type'] = 'missense'
            else:
                vf_d['prot_type'] = 'unknown'
    elif vv_key_var != 'intergenic_variant_1' and \
            re.search(r'^n\.', new_variant):
        vf_d['p_name'] = 'NULL'
        vf_d['prot_type'] = 'no protein'
    elif vv_key_var != 'intergenic_variant_1':
        vf_d['p_name'] = '?'
        vf_d['prot_type'] = 'unknown'

    # deal with +1,+2 etc
    vf_d['rna_type'] = 'neutral inferred'
    ncbi_chr = get_ncbi_chr_name(db, 'chr{}'.format(hg38_d['chr']), genome)
    # genic variants only
    if vv_key_var != 'intergenic_variant_1':
        if re.search(r'\d+[\+-][12][^\d]', vf_d['c_name']):
            vf_d['rna_type'] = 'altered inferred'
        # exons pos, etc - based on hg38
        # VV2 here we basically get "variant_exonic_positions"
        # we need the NCBI hg38 chrom
        # "NC_000004.12": {
        #     "end_exon": "21",
        #     "start_exon": "20i"
        # },

        if ncbi_chr[0] not in vv_data[vv_key_var]['variant_exonic_positions']:
            # error
            if caller == 'browser':
                send_error_email(
                    prepare_email_html(
                        'MobiDetails error',
                        """
                        <p>Insertion failed for variant features for {0} with args no chr:
                        {1}</p>
                        """.format(
                            vv_key_var,
                            ncbi_chr[0]
                        )
                    ),
                    '[MobiDetails - MD variant creation Error]'
                )
                return danger_panel(
                    'MobiDetails error {}'.format(vv_key_var),
                    """
                    Sorry, an issue occured with the variant mapping. An admin has been warned.
                    """
                )
            elif caller == 'cli':
                return {
                    'mobidetails_error':
                    """
                    Sorry, an issue occured with the variant mapping for {}.
                    """.format(vv_key_var)
                }

        vf_d['start_segment_type'] = get_segment_type_from_vv(vv_data[vv_key_var]['variant_exonic_positions'][ncbi_chr[0]]['start_exon'])
        vf_d['start_segment_number'] = get_segment_number_from_vv(vv_data[vv_key_var]['variant_exonic_positions'][ncbi_chr[0]]['start_exon'])
        vf_d['end_segment_type'] = get_segment_type_from_vv(vv_data[vv_key_var]['variant_exonic_positions'][ncbi_chr[0]]['end_exon'])
        vf_d['end_segment_number'] = get_segment_number_from_vv(vv_data[vv_key_var]['variant_exonic_positions'][ncbi_chr[0]]['end_exon'])
        if vf_d['start_segment_type'] == 'segment_type_error' or \
                vf_d['end_segment_type'] == 'segment_type_error' or \
                vf_d['start_segment_number'] == 'segment_number_error' or \
                vf_d['end_segment_number'] == 'segment_number_error':
            if caller == 'browser':
                send_error_email(
                    prepare_email_html(
                        'MobiDetails error',
                        """
                        <p>Insertion failed for variant features for {0} with args start_segment_type:
                        {1}-end_segment_type:{2}-start_segment_number:{3}-end_segment_number:{4}</p>
                        """.format(
                            vv_key_var,
                            vf_d['start_segment_type'],
                            vf_d['end_segment_type'],
                            vf_d['start_segment_number'],
                            vf_d['end_segment_number']
                        )
                    ),
                    '[MobiDetails - MD variant creation Error]'
                )
                return danger_panel(
                    'MobiDetails error {}'.format(vv_key_var),
                    """
                    Sorry, an issue occured with the variant position and intron/exon definition. An admin has been warned
                    """
                )
            elif caller == 'cli':
                return {
                    'mobidetails_error':
                    """
                    Sorry, an issue occured with the variant position and intron/exon definition for {}
                    """.format(vv_key_var)
                }
        if positions[0] != positions[1]:
            # get IVS name
            if vf_d['start_segment_type'] == 'intron':
                ivs_obj = re.search(
                    r'^\d+([\+-]\d+)_\d+([\+-]\d+)(.+)$',
                    vf_d['c_name']
                )
                if ivs_obj:
                    vf_d['ivs_name'] = 'IVS{0}{1}_IVS{2}{3}{4}'.format(
                        vf_d['start_segment_number'],
                        ivs_obj.group(1),
                        vf_d['end_segment_number'],
                        ivs_obj.group(2),
                        ivs_obj.group(3)
                    )
                else:
                    ivs_obj = re.search(
                        r'^\d+([\+-]\d+)_(\d+)([^\+-].+)$',
                        vf_d['c_name']
                    )
                    if ivs_obj:
                        vf_d['ivs_name'] = 'IVS{0}{1}_{2}{3}'.format(
                            vf_d['start_segment_number'],
                            ivs_obj.group(1),
                            ivs_obj.group(2),
                            ivs_obj.group(3)
                        )
                    else:
                        ivs_obj = re.search(
                            r'^(\d+)_\d+([\+-]\d+)(.+)$',
                            vf_d['c_name']
                        )
                        if ivs_obj:
                            vf_d['ivs_name'] = '{0}_IVS{1}{2}{3}'.format(
                                ivs_obj.group(1), vf_d['end_segment_number'],
                                ivs_obj.group(2), ivs_obj.group(3)
                            )
        else:
            # substitutions
            if vf_d['start_segment_type'] == 'intron':
                ivs_obj = re.search(r'^[\*-]?\d+([\+-]\d+)(.+)$', vf_d['c_name'])
                if ivs_obj:
                    vf_d['ivs_name'] = 'IVS{0}{1}{2}'.format(
                        vf_d['start_segment_number'],
                        ivs_obj.group(1),
                        ivs_obj.group(2)
                    )
                else:
                    send_error_email(
                        prepare_email_html(
                            'MobiDetails error',
                            """
                            <p>Issue with gene segments definition {0} in md_utilities create_var_vv</p>
                            """.format(vv_key_var)
                        ),
                        '[MobiDetails - MD variant creation Error]'
                    )
        if 'ivs_name' not in vf_d:
            vf_d['ivs_name'] = 'NULL'
    hg38_d['chr'] = ncbi_chr[0]
    record = get_value_from_tabix_file(
        'dbsnp', local_files['dbsnp']['abs_path'], hg38_d, vf_d
    )
    reg_chr = get_common_chr_name(db, ncbi_chr[0])
    hg38_d['chr'] = reg_chr[0]
    if isinstance(record, str):
        vf_d['dbsnp_id'] = 'NULL'
    else:
        match_object = re.search(r'RS=(\d+);', record[7])
        if match_object:
            pos_ref_list = re.split(',', record[3])
            pos_alt_list = re.split(',', record[4])
            if hg38_d['pos_ref'] in pos_ref_list and \
                    hg38_d['pos_alt'] in pos_alt_list:
                vf_d['dbsnp_id'] = match_object.group(1)
        # print(record[7])
    # get wt sequence using twobitreader module
    # 0-based
    if vf_d['variant_size'] < 50:
        x = int(positions[0])-26
        y = int(positions[1])+25
        # startbugfix david 20210216
        # del/dups on strand - could get bad sequences
        if res_strand['strand'] == '-' and \
            (vf_d['dna_type'] == 'indel' or
                vf_d['dna_type'] == 'deletion' or
                vf_d['dna_type'] == 'duplication'):
            pos_vcf = int(
                vv_data[vv_key_var]['primary_assembly_loci']
                [genome]['vcf']['pos']
            )
            if vf_d['dna_type'] == 'indel':
                pos_vcf -= 1
            x = pos_vcf - 25
            y = pos_vcf + int(vf_d['variant_size']) + 25
        # endbugfix
        genome = twobitreader.TwoBitFile(
            '{}.2bit'.format(
                local_files['human_genome_{}'.format(genome)]['abs_path']
            )
        )
        current_chrom = genome['chr{}'.format(hg38_d['chr'])]
        seq_slice = current_chrom[x:y].upper()
        # seq2 = current_chrom[int(positions[0])+1:int(positions[0])+2]
        # return seq2
        if res_strand['strand'] == '-':
            seq_slice = reverse_complement(seq_slice).upper()
        marker = 25 if vf_d['dna_type'] != 'insertion' else 26
        begin = seq_slice[:marker]
        middle = seq_slice[marker:len(seq_slice)-marker]
        end = seq_slice[-marker:]
        # substitutions
        # depending on whether we are genic or not
        # and if the gene is on strand - we want c. nucleotides
        temp_hgvs = hg38_d['g_name']
        if vv_key_var != 'intergenic_variant_1' and \
                'c_name' in vf_d:
            temp_hgvs = vf_d['c_name']
        if vf_d['dna_type'] == 'substitution':
            vf_d['wt_seq'] = "{0} {1} {2}".format(begin, middle, end)
            mt_obj = re.search(r'>([ATGC])$', temp_hgvs)
            vf_d['mt_seq'] = "{0} {1} {2}".format(begin, mt_obj.group(1), end)
        elif vf_d['dna_type'] == 'inversion':
            vf_d['wt_seq'] = "{0} {1} {2}".format(begin, middle, end)
            vf_d['mt_seq'] = "{0} {1} {2}".format(
                begin, reverse_complement(middle), end
            )
        elif vf_d['dna_type'] == 'indel':
            ins_obj = re.search(r'delins([ATGC]+)', temp_hgvs)
            exp_size = abs(len(middle)-len(ins_obj.group(1)))
            exp = ''
            for i in range(0, exp_size):
                exp += '-'
            if len(middle) > len(ins_obj.group(1)):
                vf_d['wt_seq'] = "{0} {1} {2}".format(begin, middle, end)
                vf_d['mt_seq'] = "{0} {1}{2} {3}".format(
                    begin, ins_obj.group(1), exp, end
                )
            else:
                vf_d['wt_seq'] = "{0} {1}{2} {3}".format(
                    begin, middle, exp, end
                )
                vf_d['mt_seq'] = "{0} {1} {2}".format(
                    begin, ins_obj.group(1), end
                )
        elif vf_d['dna_type'] == 'insertion':
            ins_obj = re.search(r'ins([ATGC]+)', temp_hgvs)
            exp = ''
            for i in range(0, len(ins_obj.group(1))):
                exp += '-'
            vf_d['wt_seq'] = "{0} {1} {2}".format(begin, exp, end)
            vf_d['mt_seq'] = "{0} {1} {2}".format(begin, ins_obj.group(1), end)
        elif vf_d['dna_type'] == 'deletion':
            vf_d['wt_seq'] = "{0} {1} {2}".format(begin, middle, end)
            exp = ''
            for i in range(0, vf_d['variant_size']):
                exp += '-'
            vf_d['mt_seq'] = "{0} {1} {2}".format(begin, exp, end)
        elif vf_d['dna_type'] == 'duplication':
            exp = ''
            for i in range(0, vf_d['variant_size']):
                exp += '-'
            vf_d['wt_seq'] = "{0} {1}{2} {3}".format(begin, middle, exp, end)
            vf_d['mt_seq'] = "{0} {1}{1} {2}".format(begin, middle, end)
    mobiuser = 'mobidetails'
    if caller == 'browser':
        if g.user is not None:
            mobiuser = g.user['username']
        vf_d['creation_user'] = get_user_id(mobiuser, db)
    elif caller == 'cli':
        vf_d['creation_user'] = g.user['id']

    today = datetime.datetime.now()
    vf_d['creation_date'] = '{0}-{1}-{2}'.format(
        today.strftime("%Y"), today.strftime("%m"), today.strftime("%d")
    )
    s = ", "
    # attributes =
    t = "', '"
    # genic variants only
    if vv_key_var != 'intergenic_variant_1':
        vf_d['gene_symbol'] = gene
        vf_d['refseq'] = acc_no
    insert_variant_feature = """
        INSERT INTO variant_feature ({0})
        VALUES ('{1}')
        RETURNING id
    """.format(
        s.join(vf_d.keys()),
        t.join(map(str, vf_d.values()))
    ).replace("'NULL'", "NULL")
    vf_id = None
    try:
        curs.execute(insert_variant_feature)
        vf_id = curs.fetchone()[0]
    except Exception as e:
        if caller == 'browser':
            send_error_email(
                prepare_email_html(
                    'MobiDetails error',
                    """
                    <p>Insertion failed for variant features for {0} with args {1}, {2}</p>
                    """.format(vv_key_var, e.args, insert_variant_feature)
                ),
                '[MobiDetails - MD variant creation Error]'
            )
            return danger_panel(
                'MobiDetails error {}'.format(vv_key_var),
                """
                Sorry, an issue occured with variant features. An admin has been warned
                """
            )
        elif caller == 'cli':
            return {
                'mobidetails_error':
                """
                Impossible to insert variant_features for {}
                """.format(vv_key_var)
            }
    insert_variant_38 = """
        INSERT INTO variant (feature_id, {0})
        VALUES ('{1}', '{2}')
    """.format(
        s.join(hg38_d.keys()),
        vf_id,
        t.join(map(str, hg38_d.values()))
    )
    try:
        curs.execute(insert_variant_38)
    except Exception as e:
        if caller == 'browser':
            send_error_email(
                prepare_email_html(
                    'MobiDetails error',
                    """
                    <p>Insertion failed for variant hg38 for {0} with args: {1}, {2}</p>
                    """.format(vv_key_var, e.args, insert_variant_38)
                ),
                '[MobiDetails - MD variant creation Error]'
            )
            return danger_panel(
                'MobiDetails error {}'.format(vv_key_var),
                """
                Sorry, an issue occured with variant mapping in hg38. An admin has been warned
                """
            )
        elif caller == 'cli':
            return {
                'mobidetails_error':
                """
                Impossible to insert variant (hg38) for {}
                """.format(vv_key_var)
            }
    if hg19_d:
        insert_variant_19 = """
            INSERT INTO variant (feature_id, {0})
            VALUES ('{1}', '{2}')
        """.format(
            s.join(hg19_d.keys()),
            vf_id,
            t.join(map(str, hg19_d.values()))
        )
        try:
            curs.execute(insert_variant_19)
        except Exception as e:
            if caller == 'browser':
                send_error_email(
                    prepare_email_html(
                        'MobiDetails error',
                        """
                        <p>Insertion failed for variant hg19 for {0} with args {1}, {2}</p>
                        """.format(vv_key_var, e.args, insert_variant_19)
                    ),
                    '[MobiDetails - MD variant creation Error]'
                )
                return danger_panel(
                    'MobiDetails error {}'.format(vv_key_var),
                    """Sorry, an issue occured with variant mapping in hg19. An admin has been warned"""
                )
            elif caller == 'cli':
                return {
                    'mobidetails_error':
                    """Impossible to insert variant (hg19) for {}""".format(vv_key_var)}
    # check users options and add the variant to the clinvar watch list if needed
    if vf_id and \
            g.user:
        curs.execute(
            """
            SELECT auto_add2clinvar_check
            FROM mobiuser
            WHERE id = %s
                AND clinvar_check = 't'
            """,
            (g.user['id'],)
        )
        auto_clinvar = curs.fetchone()
        if auto_clinvar and \
                auto_clinvar['auto_add2clinvar_check'] is True:
            # add the variant to the user's list
            curs.execute(
                """
                INSERT INTO mobiuser_favourite (mobiuser_id, feature_id, type)
                VALUES (%s, %s, 2)
                """,
                (g.user['id'], vf_id)
            )
    db.commit()
    return vf_id


def get_segment_type_from_vv(vv_expr):
    if re.match(r'^\d+i$', vv_expr):
        return 'intron'
    elif re.match(r'^\d+$', vv_expr):
        return 'exon'
    return 'segment_type_error'


def get_segment_size_from_vv(start, end):
    if isinstance(start, int) and \
            isinstance(end, int) and\
            end > start:
        return str(end - start + 1)
    return 'segment_size_error'


def get_positions_dict_from_vv_json(gene_symbol, transcript, ncbi_chr, exon_number):
    # we will find the exon start and end in the VV json file
    # print(ncbi_chr)
    # print(exon_number)
    try:
        json_file = open('{0}{1}.json'.format(
            local_files['variant_validator']['abs_path'],
            gene_symbol
        ))
    except IOError:
        # print('file_not_found_error')
        return 'file_not_found_error'
    try:
        vv_json = json.load(json_file)
    finally:
        json_file.close()
    positions = {
        'number': int(exon_number),
        'gene_symbol': gene_symbol,
        'refseq': transcript
    }
    for vv_transcript in vv_json['transcripts']:
        if vv_transcript['reference'] == transcript:
            if ncbi_chr in vv_transcript['genomic_spans']:
                # get strand
                strand = vv_transcript['genomic_spans'][ncbi_chr]['orientation']
                # we loop on exons
                for exon in vv_transcript['genomic_spans'][ncbi_chr]['exon_structure']:
                    if str(exon['exon_number']) == str(exon_number):
                        # print('exon')
                        if strand == 1:
                            positions['segment_start'] = str(exon['genomic_start'])
                            positions['segment_end'] = str(exon['genomic_end'])
                        else:
                            positions['segment_start'] = str(exon['genomic_end'])
                            positions['segment_end'] = str(exon['genomic_start'])
                        # deprecated see https://github.com/beboche/MobiDetails/issues/45
                        # positions['segment_size'] = get_segment_size_from_vv_cigar(exon['cigar'])
                        positions['segment_size'] = get_segment_size_from_vv(
                            exon['genomic_start'],
                            exon['genomic_end']
                        )
                        # if positions['segment_size'] != 'cigar_error' and \
                        #         re.search(r'^\d+$', positions['segment_start']) and \
                        #         re.search(r'^\d+$', positions['segment_end']):
                        if positions['segment_size'] != 'segment_size_error' and \
                                re.search(r'^\d+$', positions['segment_start']) and \
                                re.search(r'^\d+$', positions['segment_end']):
                            return positions
                        else:
                            return 'positions_error'
    return 'transcript_error'


def get_segment_number_from_vv(vv_expr):
    match_obj = re.search(r'^(\d+)i?$', vv_expr)
    if match_obj:
        return match_obj.group(1)
    return 'segment_number_error'


def get_genomic_transcript_positions_from_vv_json(gene_symbol, transcript, ncbi_chr, strand):
    try:
        json_file = open('{0}{1}.json'.format(
            local_files['variant_validator']['abs_path'],
            gene_symbol
        ))
    except IOError:
        return 'file_not_found_error'
    try:
        vv_json = json.load(json_file)
    finally:
        json_file.close()
    start = end = vv_strand = None
    for vv_transcript in vv_json['transcripts']:
        if vv_transcript['reference'] == transcript:
            if 'genomic_spans' in vv_transcript and \
                    ncbi_chr in vv_transcript['genomic_spans']:
                if 'start_position' in vv_transcript['genomic_spans'][ncbi_chr] and \
                        'end_position' in vv_transcript['genomic_spans'][ncbi_chr] and \
                        'orientation' in vv_transcript['genomic_spans'][ncbi_chr]:
                    start = vv_transcript['genomic_spans'][ncbi_chr]['start_position']
                    end = vv_transcript['genomic_spans'][ncbi_chr]['end_position']
                    vv_strand = '+' if vv_transcript['genomic_spans'][ncbi_chr]['orientation'] == 1 else '-'
                    if vv_strand == strand:
                        return start, end
                    else:
                        send_error_email(
                            prepare_email_html(
                                'MobiDetails error',
                                """
                                <p>Strand does not match between VV and MD for {0}({1})</p>
                                """.format(
                                    transcript,
                                    gene_symbol
                                )
                            ),
                            '[MobiDetails - Strand Error]'
                        )
                        return -2, -2
    return -1, -1


_SPLICEAI2_GENES_CACHE = {}


def _normalize_sai2_chrom(chrom):
    # normalize chromosome identifier to 'chr*' form matching protein_coding_genes.tsv
    if chrom is None:
        return ''
    chrom_str = str(chrom).strip()
    if not chrom_str:
        return ''
    if chrom_str.lower().startswith('chr'):
        chrom_str = 'chr{0}'.format(chrom_str[3:])
    else:
        chrom_str = 'chr{0}'.format(chrom_str)
    if chrom_str == 'chrMT':
        return 'chrM'
    return chrom_str


def _load_spliceai2_genes_index(tsv_path):
    # lazy mtime-aware loader for SpliceAI2 protein_coding_genes.tsv (1-based closed [gene_start, gene_end])
    try:
        st = os.stat(tsv_path)
    except (IOError, OSError):
        return {}
    cached = _SPLICEAI2_GENES_CACHE.get(tsv_path)
    if cached is not None and cached[0] == st.st_mtime:
        return cached[1]
    by_chrom_strand = {}
    try:
        with open(tsv_path, 'r', encoding='utf-8') as tsv_file:
            for raw_line in tsv_file:
                line = raw_line.strip()
                if not line or line.startswith('#'):
                    continue
                parts = line.split('\t')
                if len(parts) < 5:
                    continue
                gene_id = parts[0].strip()
                if gene_id == 'gene_id':
                    continue
                if not re.match(r'^ENSG\d+(?:\.\d+)?$', gene_id):
                    continue
                ensg_id = gene_id.split('.')[0]
                chrom_norm = _normalize_sai2_chrom(parts[1])
                strand = parts[4].strip()
                if not chrom_norm or strand not in ('+', '-'):
                    continue
                try:
                    g_start = int(parts[2])
                    g_end = int(parts[3])
                except ValueError:
                    continue
                if g_start > g_end:
                    g_start, g_end = g_end, g_start
                by_chrom_strand.setdefault((chrom_norm, strand), []).append(
                    (g_start, g_end, ensg_id)
                )
    except (IOError, OSError):
        return {}
    for entries in by_chrom_strand.values():
        entries.sort()
    _SPLICEAI2_GENES_CACHE[tsv_path] = (st.st_mtime, by_chrom_strand)
    return by_chrom_strand


def get_spliceai2_antisense_genes(chrom, pos, ref, strand, tsv_path=None):
    # return deduplicated Ensembl gene IDs on the requested strand overlapping [pos, pos+len(ref)-1]
    if strand not in ('+', '-'):
        return []
    try:
        var_start = int(pos)
    except (TypeError, ValueError):
        return []
    var_end = var_start + max(1, len(str(ref or ''))) - 1
    if tsv_path is None:
        tsv_path = '{0}protein_coding_genes.tsv'.format(
            local_files['spliceai2_folder']['abs_path']
        )
    index = _load_spliceai2_genes_index(tsv_path)
    chrom_norm = _normalize_sai2_chrom(chrom)
    hits = []
    seen = set()
    for gene_start, gene_end, ensg_id in index.get((chrom_norm, strand), ()):
        if gene_start <= var_end and var_start <= gene_end:
            if ensg_id not in seen:
                seen.add(ensg_id)
                hits.append(ensg_id)
    return hits


def build_spliceai2_antisense_info(opposite_record, pseudo_vcf, other_ids=None, tsv_path=None):
    # build browser payload for opposite-strand SpliceAI2 alert, linking existing MD variants or Ensembl IDs
    sai2_sum_col = int(external_tools['SpliceAI2']['summary_score_col'])
    if not isinstance(opposite_record, list) or len(opposite_record) <= sai2_sum_col:
        return None
    try:
        opposite_score = float(opposite_record[sai2_sum_col])
    except (TypeError, ValueError):
        return None
    opposite_strand = opposite_record[4]
    opp_md_variants = []
    for row in (other_ids or ()):
        if row and 'strand' in row and row['strand'] == opposite_strand:
            opp_md_variants.append({
                'feature_id': row['feature_id'],
                'gene_symbol': row['gene_symbol'],
                'refseq': row['refseq'],
                'c_name': row['c_name'],
                'canonical': bool(row['canonical'])
            })
    opp_md_variants.sort(
        key=lambda item: (not item['canonical'], item['gene_symbol'] or '', item['refseq'] or '')
    )
    if opp_md_variants:
        opp_ensg_genes = []
    else:
        opp_ensg_genes = get_spliceai2_antisense_genes(
            opposite_record[0],
            opposite_record[1],
            opposite_record[2],
            opposite_strand,
            tsv_path=tsv_path
        )
    return {
        'chrom': opposite_record[0],
        'pos': opposite_record[1],
        'ref': opposite_record[2],
        'alt': opposite_record[3],
        'strand': opposite_strand,
        'score': '{0:.2f}'.format(opposite_score),
        'color': get_splice_predictor_color('spliceai2', opposite_score),
        'pseudoVcf': pseudo_vcf,
        'mdVariants': opp_md_variants,
        'ensgGenes': opp_ensg_genes
    }


def _extract_vv_tx_exons(vv_transcript, ncbi_chr):
    # extract sorted RefSeq exon coordinates and transcript span from a single VV transcript dict
    genomic_spans = vv_transcript.get('genomic_spans') or {}
    if ncbi_chr not in genomic_spans:
        return None
    span = genomic_spans[ncbi_chr]
    raw_exons = span.get('exon_structure') or []
    exons = []
    for ex in raw_exons:
        try:
            exons.append({
                'num': int(ex['exon_number']),
                'start': int(ex['genomic_start']),
                'end': int(ex['genomic_end'])
            })
        except (KeyError, TypeError, ValueError):
            continue
    exons.sort(key=lambda e: e['num'])
    if not exons:
        return None
    tx_start = int(span.get('start_position', min(e['start'] for e in exons)))
    tx_end = int(span.get('end_position', max(e['end'] for e in exons)))
    return {
        'tx_start': tx_start,
        'tx_end': tx_end,
        'exons': exons
    }


def get_gene_exons_from_vv_json(gene_symbol, transcript, ncbi_chr, allowed_transcripts=None):
    """Open local VV {GENE}.json once and return (current_tx_info, alt_nm_tx_map)."""
    try:
        with open('{0}{1}.json'.format(
            local_files['variant_validator']['abs_path'],
            gene_symbol
        ), 'r', encoding='utf-8') as json_file:
            vv_json = json.load(json_file)
    except (IOError, ValueError):
        return None, {}
    if not isinstance(vv_json, dict) or 'transcripts' not in vv_json:
        return None, {}
    current_tx_info = None
    alt_tx_map = {}
    for vv_transcript in (vv_json['transcripts'] or []):
        refseq = vv_transcript.get('reference')
        if not refseq:
            continue
        if refseq == transcript:
            tx_info = _extract_vv_tx_exons(vv_transcript, ncbi_chr)
            if tx_info is not None:
                current_tx_info = tx_info
        elif refseq.startswith('NM_') and (allowed_transcripts is None or refseq in allowed_transcripts):
            tx_info = _extract_vv_tx_exons(vv_transcript, ncbi_chr)
            if tx_info is not None:
                alt_tx_map[refseq] = tx_info
    return current_tx_info, alt_tx_map


def get_exons_from_vv_json(gene_symbol, transcript, ncbi_chr):
    """Extract sorted RefSeq exon coordinates and transcript span from local VV {GENE}.json."""
    return get_gene_exons_from_vv_json(
        gene_symbol, transcript, ncbi_chr, allowed_transcripts=set()
    )[0]


def _sai2_signed_int(val):
    # format integer offsets with an explicit '+' sign when non-negative
    if val >= 0:
        return '+{0}'.format(val)
    return str(val)


def _sai2_bp_offset(val):
    # format signed genomic distance in bp (0 bp without '+', +N bp, -N bp)
    if val > 0:
        return '+{0} bp'.format(val)
    return '{0} bp'.format(val)


def _decode_spliceai2_blocks(record, pos_int):
    # decode the 4x1D (cols 5..52) and 2x2D (cols 53..82) Top-3 blocks from an 84-col SpliceAI2 TSV row
    # empty slots carry delta '-0.0' / dist '-32761' and are excluded via float(delta) > 0.0
    # genomic coordinates are always pos + dist on both '+' and '-' strands (SNVs and indels)
    def safe_float(val):
        try:
            return float(val)
        except (TypeError, ValueError):
            return 0.0

    def safe_int(val):
        try:
            return int(val)
        except (TypeError, ValueError):
            return 0

    spec_1d = [
        ('Donor Gain (DG)', 'DG', 'don', 1, 5),
        ('Donor Loss (DL)', 'DL', 'don', -1, 17),
        ('Acceptor Gain (AG)', 'AG', 'acc', 1, 29),
        ('Acceptor Loss (AL)', 'AL', 'acc', -1, 41)
    ]
    spec_2d = [
        ('Junction Gain (JG)', 'JG', 1, 53),
        ('Junction Loss (JL)', 'JL', -1, 68)
    ]

    full6 = []
    active_1d = []
    top_1d = None
    for label, short, site_type, sign, base in spec_1d:
        ranks = [None, None, None]
        for rank_idx in range(3):
            delta_val = safe_float(record[base + rank_idx])
            if delta_val > 0.0:
                ref_score = safe_float(record[base + 3 + rank_idx])
                alt_score = safe_float(record[base + 6 + rank_idx])
                dist = safe_int(record[base + 9 + rank_idx])
                signed_val = sign * delta_val
                if signed_val >= 0:
                    signed_delta = '+{0:.2f}'.format(signed_val)
                else:
                    signed_delta = '{0:.2f}'.format(signed_val)
                ranks[rank_idx] = {
                    'delta': signed_delta,
                    'color': get_splice_predictor_color('spliceai2', delta_val),
                    'detail': 'from {0:.2f} to {1:.2f} ({2})'.format(
                        ref_score, alt_score, _sai2_signed_int(dist)
                    )
                }
                site_item = {
                    'short': short, 'type': site_type, 'sign': sign, 'k': rank_idx,
                    'delta': delta_val, 'signed': signed_val, 'sTxt': signed_delta,
                    'ref': ref_score, 'alt': alt_score, 'dist': dist, 'gPos': pos_int + dist
                }
                active_1d.append(site_item)
                if rank_idx == 0 and (top_1d is None or delta_val > top_1d['delta']):
                    top_1d = site_item
        full6.append({'label': label, 'ranks': ranks})

    jxn_gains = []
    jxn_losses = []
    for label, short, sign, base in spec_2d:
        ranks = [None, None, None]
        for rank_idx in range(3):
            delta_val = safe_float(record[base + rank_idx])
            if delta_val > 0.0:
                ref_score = safe_float(record[base + 3 + rank_idx])
                alt_score = safe_float(record[base + 6 + rank_idx])
                donor_dist = safe_int(record[base + 9 + rank_idx])
                acceptor_dist = safe_int(record[base + 12 + rank_idx])
                signed_val = sign * delta_val
                if signed_val >= 0:
                    signed_delta = '+{0:.2f}'.format(signed_val)
                else:
                    signed_delta = '{0:.2f}'.format(signed_val)
                ranks[rank_idx] = {
                    'delta': signed_delta,
                    'color': get_splice_predictor_color('spliceai2', delta_val),
                    'detail': 'from {0:.2f} to {1:.2f} ({2} -> {3})'.format(
                        ref_score, alt_score,
                        _sai2_signed_int(donor_dist), _sai2_signed_int(acceptor_dist)
                    )
                }
                jxn_item = {
                    'short': short, 'sign': sign, 'k': rank_idx,
                    'delta': delta_val, 'signed': signed_val, 'sTxt': signed_delta,
                    'ref': ref_score, 'alt': alt_score,
                    'dDist': donor_dist, 'aDist': acceptor_dist,
                    'dPos': pos_int + donor_dist, 'aPos': pos_int + acceptor_dist
                }
                if sign > 0:
                    jxn_gains.append(jxn_item)
                else:
                    jxn_losses.append(jxn_item)
        full6.append({'label': label, 'ranks': ranks})

    return full6, active_1d, top_1d, jxn_gains, jxn_losses


def _find_spliceai2_exon_site(g_pos, tx_exons, strand, tx_start, tx_end, site_type, abolished_anchors=None):
    # map a genomic donor/acceptor coordinate to a RefSeq exon boundary using STAR 1-based closed intron anchors
    # '+' strand: canonical donor c5 = exon_end + 1, acceptor c3 = exon_start - 1
    # '-' strand: canonical donor c5 = exon_start - 1, acceptor c3 = exon_end + 1
    # returns (exon_index, shift_bp): 0 = canonical, >0 = exon extension (<=300 bp, or <=1000 bp if boundary abolished), <0 = exon truncation
    anchor_key = 'c5'
    if site_type != 'don':
        anchor_key = 'c3'
    exon_count = len(tx_exons)

    # check exact canonical match first
    for idx, exon in enumerate(tx_exons):
        if exon[anchor_key] is not None and exon[anchor_key] == g_pos:
            return idx, 0

    # search for the closest valid in-bounds exon boundary (300 bp cap, or 1000 bp if boundary abolished)
    best_idx = -1
    best_abs_dist = None
    best_shift = None
    for idx, exon in enumerate(tx_exons):
        if exon[anchor_key] is None:
            continue
        if site_type == 'don':
            if strand == '+':
                shift = g_pos - exon['c5']
                opp_bound = exon['c3'] if exon['c3'] is not None else tx_start
                next_acc = tx_exons[idx + 1]['c3'] if idx + 1 < exon_count else None
                in_bounds = g_pos > opp_bound and (next_acc is None or g_pos < next_acc)
            else:
                shift = exon['c5'] - g_pos
                opp_bound = exon['c3'] if exon['c3'] is not None else tx_end
                next_acc = tx_exons[idx + 1]['c3'] if idx + 1 < exon_count else None
                in_bounds = g_pos < opp_bound and (next_acc is None or g_pos > next_acc)
        else:
            if strand == '+':
                shift = exon['c3'] - g_pos
                prev_don = tx_exons[idx - 1]['c5'] if idx > 0 else None
                opp_bound = exon['c5'] if exon['c5'] is not None else tx_end
                in_bounds = (prev_don is None or g_pos > prev_don) and g_pos < opp_bound
            else:
                shift = g_pos - exon['c3']
                prev_don = tx_exons[idx - 1]['c5'] if idx > 0 else None
                opp_bound = exon['c5'] if exon['c5'] is not None else tx_start
                in_bounds = (prev_don is None or g_pos < prev_don) and g_pos > opp_bound
        if not in_bounds:
            continue
        abs_dist = abs(shift)
        max_ext = 300
        if abolished_anchors and (anchor_key, exon[anchor_key]) in abolished_anchors:
            max_ext = 1000
        if shift > 0 and abs_dist > max_ext:
            continue
        if best_abs_dist is None or abs_dist < best_abs_dist:
            best_abs_dist = abs_dist
            best_idx = idx
            best_shift = shift

    if best_idx == -1:
        return -1, None
    return best_idx, best_shift


_SAI2_WT_ARC_MIN = 0.05
_SAI2_ECHO_WT_MIN = 0.20
_SAI2_RETENTION_REF_MIN = 0.30
_SAI2_ABOLITION_RETENTION_MAX = 0.01
_SAI2_BASAL_WT_MIN = 0.40
_SAI2_EXON_MIN_HEIGHT_SCALE = 0.25
_SAI2_ARC_VISIBLE_MIN = 0.02


def _get_spliceai2_thresholds():
    sub_min = float(predictor_thresholds.get('spliceai2_sub_min', 0.05))
    t_min = float(predictor_thresholds.get('spliceai2_min', 0.1))
    t_mid = float(predictor_thresholds.get('spliceai2_mid', 0.25))
    t_max = float(predictor_thresholds.get('spliceai2_max', 0.5))
    sub_min = min(sub_min, t_min)
    t_mid = max(t_mid, t_min)
    t_max = max(t_max, t_mid)
    return (sub_min, t_min, t_mid, t_max)


def _get_spliceai2_abolished_anchors(tx_exons, active_1d, jxn_losses, var_start, var_end):
    # collect canonical exon boundaries ('c5'/'c3', g_coord) abolished by 1D loss or nearby canonical 2D loss
    _, sai2_min, _, _ = _get_spliceai2_thresholds()
    lost_1d = set()
    for site in active_1d:
        if site['sign'] < 0 and site['delta'] >= sai2_min:
            lost_1d.add((site['type'], site['gPos']))

    abolished = set()
    # Condition 1: direct 1D loss on canonical donor (c5) or acceptor (c3)
    for exon in tx_exons:
        if exon['c5'] is not None and ('don', exon['c5']) in lost_1d:
            abolished.add(('c5', exon['c5']))
        if exon['c3'] is not None and ('acc', exon['c3']) in lost_1d:
            abolished.add(('c3', exon['c3']))

    # Condition 2: canonical 2D loss fallback when neither anchor was captured by 1D Top-3
    canon_loss_pairs = set()
    for jl in jxn_losses:
        if jl['delta'] >= sai2_min:
            canon_loss_pairs.add((jl['dPos'], jl['aPos']))

    if canon_loss_pairs:
        for idx in range(len(tx_exons) - 1):
            d_ex = tx_exons[idx]
            a_ex = tx_exons[idx + 1]
            d_c5 = d_ex['c5']
            a_c3 = a_ex['c3']
            if d_c5 is None or a_c3 is None:
                continue
            if (d_c5, a_c3) not in canon_loss_pairs:
                continue
            if ('don', d_c5) in lost_1d or ('acc', a_c3) in lost_1d:
                continue
            # unlock only the exon anchor near the variant (+/-300 bp around exon span)
            if (d_ex['start'] - 300) <= var_end and var_start <= (d_ex['end'] + 300):
                abolished.add(('c5', d_c5))
            if (a_ex['start'] - 300) <= var_end and var_start <= (a_ex['end'] + 300):
                abolished.add(('c3', a_c3))

    return abolished


def _vcf_indel_seg_adj(pos_int, ref_seq, alt_seq, seg_lo, seg_hi):
    # compute exact mRNA length adjustment (bp) when a VCF indel overlaps an included segment [seg_lo, seg_hi]
    # strips shared VCF prefix/suffix anchor bases first so anchor-adjacent indels do not flip reading-frame parity
    if len(ref_seq) == len(alt_seq):
        return 0
    trimmed_ref = ref_seq
    trimmed_alt = alt_seq
    mut_start = pos_int
    while trimmed_ref and trimmed_alt and trimmed_ref[0] == trimmed_alt[0]:
        trimmed_ref = trimmed_ref[1:]
        trimmed_alt = trimmed_alt[1:]
        mut_start += 1
    while trimmed_ref and trimmed_alt and trimmed_ref[-1] == trimmed_alt[-1]:
        trimmed_ref = trimmed_ref[:-1]
        trimmed_alt = trimmed_alt[:-1]

    if not trimmed_ref and trimmed_alt:
        # pure insertion between mut_start - 1 and mut_start (inclusive of seg_lo boundary)
        if seg_lo <= mut_start <= seg_hi:
            return len(trimmed_alt)
        return 0
    if trimmed_ref and not trimmed_alt:
        # pure deletion covering [mut_start, mut_start + len(trimmed_ref) - 1]
        del_end = mut_start + len(trimmed_ref) - 1
        overlap_bp = min(del_end, seg_hi) - max(mut_start, seg_lo) + 1
        if overlap_bp > 0:
            return -overlap_bp
        return 0
    # complex delins: adjust only when the entire mutated span lies inside [seg_lo, seg_hi]
    del_end = mut_start + len(trimmed_ref) - 1
    if mut_start >= seg_lo and del_end <= seg_hi:
        return len(trimmed_alt) - len(trimmed_ref)
    return 0


def parse_spliceai2_record(record, pos, ref, alt, strand, vv_tx_info, transcript_id=None, c_name=None):
    # decode an 84-column SpliceAI2 TSV record against RefSeq exon boundaries
    # returns table data (outcomes, full6, top1DTag, summary) and Sashimi SVG payload (plotData)
    if not isinstance(record, list) or len(record) < 84:
        return None

    chrom = record[0]
    try:
        pos_int = int(pos)
    except (TypeError, ValueError):
        pos_int = 0
    ref_seq = str(ref or '')
    alt_seq = str(alt or '')
    var_start = pos_int
    var_end = pos_int + max(1, len(ref_seq)) - 1
    indel_delta = len(alt_seq) - len(ref_seq)
    try:
        summary = max(0.0, float(record[83]))
    except (TypeError, ValueError):
        summary = 0.0
    is_non_coding = bool(transcript_id and str(transcript_id).startswith('NR_'))
    sai2_sub_min, sai2_min, sai2_mid, _ = _get_spliceai2_thresholds()
    sai2_min_str = '{0:.2f}'.format(sai2_min)

    # build transcript exon table with canonical STAR intron anchors (c5=5'ss donor, c3=3'ss acceptor)
    raw_exons = []
    tx_start = pos_int
    tx_end = pos_int
    if isinstance(vv_tx_info, dict) and vv_tx_info.get('exons'):
        raw_exons = sorted(vv_tx_info['exons'], key=lambda ex: ex['num'])
        tx_start = int(vv_tx_info.get('tx_start', min(ex['start'] for ex in raw_exons)))
        tx_end = int(vv_tx_info.get('tx_end', max(ex['end'] for ex in raw_exons)))

    exon_count = len(raw_exons)
    tx_exons = []
    for idx, ex in enumerate(raw_exons):
        donor_anchor = None
        if idx < exon_count - 1:
            donor_anchor = ex['end'] + 1 if strand == '+' else ex['start'] - 1
        acceptor_anchor = None
        if idx > 0:
            acceptor_anchor = ex['start'] - 1 if strand == '+' else ex['end'] + 1
        tx_exons.append({
            'num': ex['num'],
            'start': ex['start'],
            'end': ex['end'],
            'cds': not is_non_coding,
            'c5': donor_anchor,
            'c3': acceptor_anchor,
            'altScale': 1.0,
            'skipDeltas': [],
            'maxInGain': 0.0,
            'maxOutGain': 0.0,
            'skippedBy': [],
            'lostBy': [],
            'exts': [],
            'truncs': []
        })
    var_outside_tx = bool(exon_count > 0 and (var_end < tx_start or var_start > tx_end))

    # step 1: decode raw Top-3 1D and 2D blocks from the 84-column TSV row
    full6, active_1d, top_1d, jxn_gains, jxn_losses = _decode_spliceai2_blocks(record, pos_int)
    if top_1d:
        top_1d_tag = '{0}, {1}'.format(top_1d['short'], _sai2_signed_int(top_1d['dist']))
    else:
        top_1d_tag = '{0} strand'.format(strand)

    def is_intra_insertion(dist_val, ref_score):
        # in SpliceAI2/model.py, bases inside an insertion collapse to dist == len(ref)-1 and have ref == 0.0
        return indel_delta > 0 and dist_val == (len(ref_seq) - 1) and ref_score == 0.0

    def is_canonical_abolition(ref_val, alt_val, delta_val):
        # canonical 2D/1D loss with >= 99% linear usage collapse ((alt / ref)^3 <= 0.01)
        if ref_val < _SAI2_RETENTION_REF_MIN or delta_val < sai2_mid:
            return False
        return (max(0.0, alt_val) / ref_val) ** 3 <= _SAI2_ABOLITION_RETENTION_MAX

    def get_phase_tag(nt_delta, is_gain):
        if is_non_coding:
            return 'non-coding transcript'
        if abs(nt_delta) % 3 == 0:
            if is_gain:
                return 'multiple of 3 bp, frame-preserving length; check PTC'
            return 'multiple of 3 bp, frame-preserving length'
        return 'not a multiple of 3 bp, frameshift if coding'

    def get_short_phase(nt_delta):
        if is_non_coding:
            return 'non-coding'
        if abs(nt_delta) % 3 == 0:
            return 'in-frame'
        return 'frameshift'

    def _short_phase_from_tag(tag_val):
        if not tag_val:
            return ''
        if 'non-coding' in tag_val:
            return 'non-coding'
        if 'frameshift' in tag_val:
            return 'frameshift'
        if 'frame-preserving' in tag_val or 'in-frame' in tag_val:
            return 'in-frame'
        return ''

    def _split_sai2_desc(coord_str, desc_str):
        prefix_comma = '{0}, '.format(coord_str)
        if desc_str.startswith(prefix_comma):
            return desc_str[len(prefix_comma):]
        prefix_space = '{0} '.format(coord_str)
        if desc_str.startswith(prefix_space):
            rem = desc_str[len(prefix_space):]
            if rem.startswith('(') and rem.endswith(')') and rem.count('(') == 1:
                return rem[1:-1]
            return rem
        return desc_str

    def match_1d_site(typed_targets, expected_sign):
        # match exact (0 bp), typed (don/acc), same-polarity 1D sites >= sai2_sub_min per distinct target endpoint
        best_by_target = {}
        for target_pos, target_type in typed_targets:
            t_key = (target_pos, target_type)
            for site in active_1d:
                if site['sign'] != expected_sign or site['delta'] < sai2_sub_min:
                    continue
                if site['gPos'] == target_pos and site['type'] == target_type:
                    prev = best_by_target.get(t_key)
                    if prev is None or (site['delta'], -site['k'], -abs(site['dist'])) > (
                        prev['delta'], -prev['k'], -abs(prev['dist'])
                    ):
                        best_by_target[t_key] = site
        if not best_by_target:
            return '-', None, '', []
        matched = sorted(
            best_by_target.values(),
            key=lambda s: (-s['delta'], s['k'], abs(s['dist']), s['short'], s['dist'])
        )[:2]
        site_lines = []
        for site in matched:
            site_lines.append({
                'delta': site['sTxt'],
                'color': get_splice_predictor_color('spliceai2', site['delta']),
                'sub': '({0}, {1})'.format(site['short'], _sai2_bp_offset(site['dist']))
            })
        best_site = matched[0]
        site_color = site_lines[0]['color']
        if len(matched) == 1:
            site_sub = site_lines[0]['sub']
        else:
            sec = matched[1]
            site_sub = '({0}, {1}; {2} {3}, {4})'.format(
                best_site['short'], _sai2_bp_offset(best_site['dist']),
                sec['short'], sec['sTxt'], _sai2_bp_offset(sec['dist'])
            )
        return best_site['sTxt'], site_color, site_sub, site_lines

    def add_exon_ext(exon, ext_start, ext_end, outcome_id, bp_val, score_val):
        if bp_val <= 0 or ext_end < ext_start:
            return
        for existing in exon['exts']:
            if existing['start'] == ext_start and existing['end'] == ext_end:
                existing['score'] = max(existing['score'], score_val)
                if outcome_id not in existing['oids']:
                    existing['oids'].append(outcome_id)
                    existing['oid'] = ','.join(existing['oids'])
                return
        exon['exts'].append({
            'start': ext_start, 'end': ext_end,
            'oid': outcome_id, 'oids': [outcome_id],
            'bp': bp_val, 'score': score_val
        })

    def add_exon_trunc(exon, trunc_start, trunc_end, outcome_id, bp_val):
        if trunc_end < trunc_start:
            return
        for existing in exon['truncs']:
            if existing['start'] == trunc_start and existing['end'] == trunc_end:
                if outcome_id not in existing['oids']:
                    existing['oids'].append(outcome_id)
                    existing['oid'] = ','.join(existing['oids'])
                return
        exon['truncs'].append({
            'start': trunc_start, 'end': trunc_end,
            'oid': outcome_id, 'oids': [outcome_id], 'bp': bp_val
        })

    outcomes = []
    alt_jxns = []
    ref_jxns = []
    pseudo_exons = []
    used_gain_idx = set()
    out_counter = 0
    loss_counter = 0
    rule4_1d_bind = None
    rule4_exon_idx = -1
    covered_1d_sites = set()
    loss_site_oids = {}
    loss_key_map = {}

    # Guard 0: variant lies completely outside the displayed RefSeq transcript span
    is_oob_guard = bool(var_outside_tx and (summary > 0.0 or jxn_gains or jxn_losses))
    if is_oob_guard:
        max_jxn = 0.0
        for jxn in jxn_gains + jxn_losses:
            if jxn['delta'] > max_jxn:
                max_jxn = jxn['delta']
        if max_jxn > 0.0:
            oob_j_delta = '{0:.2f}'.format(max_jxn)
            oob_j_color = get_splice_predictor_color('spliceai2', max_jxn)
            oob_j_sub = '(strand-level)'
            oob_j_lines = [{'delta': oob_j_delta, 'color': oob_j_color, 'sub': oob_j_sub}]
        else:
            oob_j_delta, oob_j_color, oob_j_sub, oob_j_lines = '-', None, '', []
        if top_1d:
            site_delta = top_1d['sTxt']
            site_color = get_splice_predictor_color('spliceai2', top_1d['delta'])
            site_sub = '({0}, {1})'.format(top_1d['short'], _sai2_bp_offset(top_1d['dist']))
            site_lines = [{'delta': site_delta, 'color': site_color, 'sub': site_sub}]
        else:
            site_delta, site_color, site_sub, site_lines = '-', None, '', []
        oob_coord = '{0}:{1}'.format(chrom, pos_int)
        oob_conseq = 'Variant lies outside transcribed span ({0}:{1}-{2})'.format(chrom, tx_start, tx_end)
        outcomes.append({
            'id': 'oob',
            'feat': 'Outside {0} bounds:'.format(transcript_id or 'transcript'),
            'jDelta': oob_j_delta,
            'jColor': oob_j_color,
            'jSub': oob_j_sub,
            'jLines': oob_j_lines,
            'sDelta': site_delta, 'sColor': site_color, 'sSub': site_sub, 'sLines': site_lines,
            'desc': 'Variant {0}:{1} lies outside transcribed span ({0}:{2}-{3})'.format(
                chrom, pos_int, tx_start, tx_end
            ),
            'coord': oob_coord,
            'consequence': oob_conseq,
            'conseqSeverity': 'neutral',
            'shortPhase': ''
        })
    else:
        abolished_anchors = _get_spliceai2_abolished_anchors(
            tx_exons, active_1d, jxn_losses, var_start, var_end
        )

        # ------------------------------------------------------------------
        # Rule 1: coupled 2-junction intronic pseudo-exon (Cryptic exon)
        # triggers when two gained junctions bridge adjacent canonical exons
        # (Exon i 5'ss -> intronic 3'ss AND intronic 5'ss -> Exon i+1 3'ss),
        # defining a 15..1000 bp intronic exon with >=20 bp flanking introns,
        # min(delta) >= sai2_sub_min and max(delta) >= sai2_min
        # ------------------------------------------------------------------
        for idx_up in range(len(jxn_gains)):
            for idx_dn in range(len(jxn_gains)):
                if idx_up == idx_dn or idx_up in used_gain_idx or idx_dn in used_gain_idx:
                    continue
                j_up = jxn_gains[idx_up]
                j_dn = jxn_gains[idx_dn]
                if min(j_up['delta'], j_dn['delta']) < sai2_sub_min or max(j_up['delta'], j_dn['delta']) < sai2_min:
                    continue
                if is_intra_insertion(j_up['aDist'], j_up['ref']) or is_intra_insertion(j_dn['dDist'], j_dn['ref']):
                    continue
                donor_idx, donor_shift = _find_spliceai2_exon_site(
                    j_up['dPos'], tx_exons, strand, tx_start, tx_end, 'don'
                )
                acceptor_idx, acceptor_shift = _find_spliceai2_exon_site(
                    j_dn['aPos'], tx_exons, strand, tx_start, tx_end, 'acc'
                )
                if donor_idx != -1 and donor_shift == 0 and acceptor_idx == donor_idx + 1 and acceptor_shift == 0:
                    if strand == '+':
                        pe_start = j_up['aPos'] + 1
                        pe_end = j_dn['dPos'] - 1
                    else:
                        pe_start = j_dn['dPos'] + 1
                        pe_end = j_up['aPos'] - 1
                    ref_span = pe_end - pe_start + 1
                    intr_lo = min(tx_exons[donor_idx]['end'], tx_exons[acceptor_idx]['end'])
                    intr_hi = max(tx_exons[donor_idx]['start'], tx_exons[acceptor_idx]['start'])
                    flank_ok = abs(j_up['aPos'] - j_up['dPos']) >= 20 and abs(j_dn['aPos'] - j_dn['dPos']) >= 20
                    mrna_bp = ref_span + _vcf_indel_seg_adj(pos_int, ref_seq, alt_seq, pe_start, pe_end)
                    if 15 <= ref_span <= 1000 and mrna_bp >= 15 and flank_ok and pe_start > intr_lo and pe_end < intr_hi:
                        used_gain_idx.add(idx_up)
                        used_gain_idx.add(idx_dn)
                        if j_up['alt'] > tx_exons[donor_idx]['maxOutGain']:
                            tx_exons[donor_idx]['maxOutGain'] = j_up['alt']
                        if j_dn['alt'] > tx_exons[acceptor_idx]['maxInGain']:
                            tx_exons[acceptor_idx]['maxInGain'] = j_dn['alt']
                        out_counter += 1
                        outcome_id = 'o{0}'.format(out_counter)
                        arc_color = '#c53030' if out_counter == 1 else '#0f766e'
                        donor_num = tx_exons[donor_idx]['num']
                        acceptor_num = tx_exons[acceptor_idx]['num']
                        pe_legs = [
                            (0, j_up, 'Ex{0}->PE'.format(donor_num)),
                            (1, j_dn, 'PE->Ex{0}'.format(acceptor_num))
                        ]
                        pe_legs.sort(key=lambda item: (-item[1]['delta'], item[1]['k'], item[0]))
                        pe_j_lines = []
                        for _, leg_jx, leg_lbl in pe_legs:
                            pe_j_lines.append({
                                'delta': leg_jx['sTxt'],
                                'color': get_splice_predictor_color('spliceai2', leg_jx['delta']),
                                'sub': '(from {0:.2f} to {1:.2f}, {2})'.format(
                                    leg_jx['ref'], leg_jx['alt'], leg_lbl
                                )
                            })
                        pe_j_sub = '({0} {1} from {2:.2f} to {3:.2f}; {4} {5} from {6:.2f} to {7:.2f})'.format(
                            pe_legs[0][2], pe_legs[0][1]['sTxt'], pe_legs[0][1]['ref'], pe_legs[0][1]['alt'],
                            pe_legs[1][2], pe_legs[1][1]['sTxt'], pe_legs[1][1]['ref'], pe_legs[1][1]['alt']
                        )
                        site_delta, site_color, site_sub, site_lines = match_1d_site(
                            [(j_up['aPos'], 'acc'), (j_dn['dPos'], 'don')], 1
                        )
                        covered_1d_sites.add(('don', j_up['dPos'], 1))
                        covered_1d_sites.add(('acc', j_up['aPos'], 1))
                        covered_1d_sites.add(('don', j_dn['dPos'], 1))
                        covered_1d_sites.add(('acc', j_dn['aPos'], 1))
                        outcomes.append({
                            'id': outcome_id,
                            'feat': 'Cryptic exon (Exon {0}-Exon {1}):'.format(
                                tx_exons[donor_idx]['num'], tx_exons[acceptor_idx]['num']
                            ),
                            'optLabel': 'Pseudo-exon Exon {0}\u2013{1} (+{2} bp, {3})'.format(
                                tx_exons[donor_idx]['num'], tx_exons[acceptor_idx]['num'],
                                mrna_bp, get_short_phase(mrna_bp)
                            ),
                            'jDelta': pe_j_lines[0]['delta'],
                            'jColor': pe_j_lines[0]['color'],
                            'jSub': pe_j_sub,
                            'jLines': pe_j_lines,
                            'sDelta': site_delta, 'sColor': site_color, 'sSub': site_sub, 'sLines': site_lines,
                            'desc': '{0}:{1}-{2}, +{3} bp intronic inclusion'.format(
                                chrom, pe_start, pe_end, mrna_bp
                            ),
                            'coord': '{0}:{1}-{2}'.format(chrom, pe_start, pe_end),
                            'consequence': '+{0} bp intronic inclusion'.format(mrna_bp),
                            'conseqSeverity': 'high' if get_short_phase(mrna_bp) == 'frameshift' else 'moderate',
                            'phase': get_phase_tag(mrna_bp, True),
                            'shortPhase': get_short_phase(mrna_bp)
                        })
                        pseudo_exons.append({
                            'num': 'PE', 'start': pe_start, 'end': pe_end, 'bp': mrna_bp,
                            'cds': False, 'pseudo': True, 'oid': outcome_id, 'col': arc_color,
                            'wt': pe_legs[0][1]['ref'],
                            'alt': pe_legs[0][1]['alt']
                        })
                        for jx in (j_up, j_dn):
                            alt_jxns.append({
                                'd': jx['dPos'], 'a': jx['aPos'], 'score': jx['alt'],
                                'ref': jx['ref'], 'delta': jx['delta'], 'oid': outcome_id,
                                'col': arc_color, 'tPref': 0.50, 'desc': 'Cryptic exon junction'
                            })
                            if jx['ref'] >= _SAI2_WT_ARC_MIN:
                                ref_jxns.append({
                                    'd': jx['dPos'], 'a': jx['aPos'], 'score': jx['ref'],
                                    'oid': outcome_id, 'tPref': 0.50, 'desc': 'WT Cryptic exon junction'
                                })

        # track Rule 1 pseudo-exon splice anchors and order-independent primary NM_curr endpoints
        pe_donors = set()
        pe_acceptors = set()
        for pe in pseudo_exons:
            if strand == '+':
                pe_donors.add(pe['end'] + 1)
                pe_acceptors.add(pe['start'] - 1)
            else:
                pe_donors.add(pe['start'] - 1)
                pe_acceptors.add(pe['end'] + 1)

        covered_nm_donors = set()
        covered_nm_acceptors = set()
        for u_idx in used_gain_idx:
            covered_nm_donors.add(jxn_gains[u_idx]['dPos'])
            covered_nm_acceptors.add(jxn_gains[u_idx]['aPos'])

        for idx, jg in enumerate(jxn_gains):
            if idx in used_gain_idx:
                continue
            if jg['delta'] < sai2_min:
                continue
            intra_ins_pre = is_intra_insertion(jg['dDist'], jg['ref']) or is_intra_insertion(jg['aDist'], jg['ref'])
            d_oob_pre = exon_count > 0 and (jg['dPos'] < tx_start or jg['dPos'] > tx_end)
            a_oob_pre = exon_count > 0 and (jg['aPos'] < tx_start or jg['aPos'] > tx_end)
            if d_oob_pre or a_oob_pre or intra_ins_pre:
                continue
            d_idx_pre, _ = _find_spliceai2_exon_site(
                jg['dPos'], tx_exons, strand, tx_start, tx_end, 'don', abolished_anchors
            )
            a_idx_pre, _ = _find_spliceai2_exon_site(
                jg['aPos'], tx_exons, strand, tx_start, tx_end, 'acc', abolished_anchors
            )
            if d_idx_pre != -1 and a_idx_pre != -1:
                covered_nm_donors.add(jg['dPos'])
                covered_nm_acceptors.add(jg['aPos'])

        # ------------------------------------------------------------------
        # Rule 2: remaining gained junctions (JG) in strict priority order:
        #   2a) out-of-bounds / boundary-crossing junctions
        #   2b) intra-insertion gains (ref == 0.0 at collapsed anchor dist)
        #   2c) single-exon genes (de novo intron creation)
        #   2d) canonical reinforcement (adjacent exons, shift == 0)
        #   2e) exitron (intra-exonic splicing within a single exon)
        #   2f) exon(s) skipping (acceptor_idx > donor_idx + 1)
        #   2g) cryptic 3'ss or 5'ss
        #   2h) dual cryptic 5'ss/3'ss, PE-anchored, semi-anchored, or unannotated novel splice sites
        # filter: ignore <sai2_min noise and 4-lock partner echoes
        # ------------------------------------------------------------------
        for idx, jg in enumerate(jxn_gains):
            if idx in used_gain_idx:
                continue
            if jg['delta'] < sai2_min:
                continue

            donor_idx, donor_shift = _find_spliceai2_exon_site(
                jg['dPos'], tx_exons, strand, tx_start, tx_end, 'don', abolished_anchors
            )
            acceptor_idx, acceptor_shift = _find_spliceai2_exon_site(
                jg['aPos'], tx_exons, strand, tx_start, tx_end, 'acc', abolished_anchors
            )
            intra_ins = is_intra_insertion(jg['dDist'], jg['ref']) or is_intra_insertion(jg['aDist'], jg['ref'])
            donor_outside = exon_count > 0 and (jg['dPos'] < tx_start or jg['dPos'] > tx_end)
            acceptor_outside = exon_count > 0 and (jg['aPos'] < tx_start or jg['aPos'] > tx_end)
            d_is_pe = jg['dPos'] in pe_donors
            a_is_pe = jg['aPos'] in pe_acceptors

            # 4-lock filter for redundant pre-existing non-RefSeq partner echoes
            if not donor_outside and not acceptor_outside and not intra_ins:
                u_pos = None
                u_type = None
                s_covered = False
                s_canon = None
                if donor_idx == -1 and not d_is_pe and acceptor_idx != -1:
                    u_pos = jg['dPos']
                    u_type = 'don'
                    s_covered = jg['aPos'] in covered_nm_acceptors
                    s_canon = tx_exons[acceptor_idx]['c3']
                elif acceptor_idx == -1 and not a_is_pe and donor_idx != -1:
                    u_pos = jg['aPos']
                    u_type = 'acc'
                    s_covered = jg['dPos'] in covered_nm_donors
                    s_canon = tx_exons[donor_idx]['c5']
                if u_pos is not None and s_covered:
                    has_1d_gain_at_u = any(
                        s['sign'] > 0 and s['delta'] >= sai2_sub_min and s['type'] == u_type and s['gPos'] == u_pos
                        for s in active_1d
                    )
                    if not has_1d_gain_at_u:
                        had_wt_pair_loss = s_canon is not None and any(
                            (
                                (u_type == 'don' and jl['dPos'] == u_pos and jl['aPos'] == s_canon) or
                                (u_type == 'acc' and jl['aPos'] == u_pos and jl['dPos'] == s_canon)
                            ) and jl['ref'] >= sai2_sub_min
                            for jl in jxn_losses
                        )
                        had_wt_1d_site = any(
                            s['sign'] < 0 and s['ref'] >= _SAI2_ECHO_WT_MIN and s['type'] == u_type and s['gPos'] == u_pos
                            for s in active_1d
                        )
                        if had_wt_pair_loss or had_wt_1d_site:
                            continue

            is_forward_coords = (
                (strand == '+' and jg['dPos'] < jg['aPos']) or
                (strand == '-' and jg['dPos'] > jg['aPos'])
            )
            exitron_idx = -1
            if not donor_outside and not acceptor_outside and not intra_ins and is_forward_coords:
                if donor_idx != -1 and acceptor_idx == donor_idx:
                    exitron_idx = donor_idx
                else:
                    for ex_i, ex_obj in enumerate(tx_exons):
                        if ex_obj['start'] < jg['dPos'] < ex_obj['end'] and ex_obj['start'] < jg['aPos'] < ex_obj['end']:
                            exitron_idx = ex_i
                            break
            is_exitron = exitron_idx != -1
            is_valid_forward_jxn = is_forward_coords and (
                is_exitron or not (donor_idx != -1 and acceptor_idx != -1 and acceptor_idx < donor_idx)
            )

            out_counter += 1
            outcome_id = 'o{0}'.format(out_counter)
            arc_color = '#c53030' if out_counter == 1 else '#0f766e'

            site_delta, site_color, site_sub, site_lines = match_1d_site(
                [(jg['dPos'], 'don'), (jg['aPos'], 'acc')], 1
            )

            # record exon extensions, truncations, and rescuing gains for valid in-bounds junctions
            donor_ext_adj = 0
            acceptor_ext_adj = 0
            if not donor_outside and not acceptor_outside and not intra_ins and is_valid_forward_jxn:
                if is_exitron:
                    add_exon_trunc(
                        tx_exons[exitron_idx],
                        min(jg['dPos'], jg['aPos']),
                        max(jg['dPos'], jg['aPos']),
                        outcome_id,
                        -(abs(jg['aPos'] - jg['dPos']) + 1)
                    )
                else:
                    if acceptor_idx != -1:
                        if jg['alt'] > tx_exons[acceptor_idx]['maxInGain']:
                            tx_exons[acceptor_idx]['maxInGain'] = jg['alt']
                    if donor_idx != -1:
                        if jg['alt'] > tx_exons[donor_idx]['maxOutGain']:
                            tx_exons[donor_idx]['maxOutGain'] = jg['alt']
                    if donor_idx != -1 and donor_shift:
                        exon = tx_exons[donor_idx]
                        if donor_shift > 0:
                            ext_start = (exon['end'] + 1) if strand == '+' else (jg['dPos'] + 1)
                            ext_end = (jg['dPos'] - 1) if strand == '+' else (exon['start'] - 1)
                            donor_ext_adj = _vcf_indel_seg_adj(pos_int, ref_seq, alt_seq, ext_start, ext_end)
                            add_exon_ext(
                                exon, ext_start, ext_end, outcome_id,
                                donor_shift + donor_ext_adj, jg['alt']
                            )
                        else:
                            trunc_start = jg['dPos'] if strand == '+' else exon['start']
                            trunc_end = exon['end'] if strand == '+' else jg['dPos']
                            add_exon_trunc(exon, trunc_start, trunc_end, outcome_id, donor_shift)
                    if acceptor_idx != -1 and acceptor_shift:
                        exon = tx_exons[acceptor_idx]
                        if acceptor_shift > 0:
                            ext_start = (jg['aPos'] + 1) if strand == '+' else (exon['end'] + 1)
                            ext_end = (exon['start'] - 1) if strand == '+' else (jg['aPos'] - 1)
                            acceptor_ext_adj = _vcf_indel_seg_adj(pos_int, ref_seq, alt_seq, ext_start, ext_end)
                            add_exon_ext(
                                exon, ext_start, ext_end, outcome_id,
                                acceptor_shift + acceptor_ext_adj, jg['alt']
                            )
                        else:
                            trunc_start = exon['start'] if strand == '+' else jg['aPos']
                            trunc_end = jg['aPos'] if strand == '+' else exon['end']
                            add_exon_trunc(exon, trunc_start, trunc_end, outcome_id, acceptor_shift)

            phase_tag = ''
            opt_label = ''
            conseq_sev = 'neutral'
            conseq_main = ''
            conseq_note = ''
            if donor_outside and acceptor_outside:
                feat = 'Out-of-bounds junction:'
                desc = '{0}:{1}->{2} falls outside transcript span ({0}:{3}-{4})'.format(
                    chrom, jg['dPos'], jg['aPos'], tx_start, tx_end
                )
            elif donor_outside or acceptor_outside:
                feat = 'Boundary-crossing junction:'
                desc = '{0}:{1}->{2} crosses transcript 5\'/3\' boundary'.format(chrom, jg['dPos'], jg['aPos'])
                conseq_sev = 'low'
            elif intra_ins:
                feat = 'Intra-insertion junction gain:'
                desc = '{0}:{1}->{2}, gain at/within inserted sequence (exact position and frame indeterminable from TSV)'.format(
                    chrom, jg['dPos'], jg['aPos']
                )
                conseq_sev = 'moderate'
            elif exon_count == 1:
                feat = 'De novo intron creation:'
                desc = '{0}:{1}->{2} within single-exon transcript'.format(chrom, jg['dPos'], jg['aPos'])
                conseq_sev = 'moderate'
            elif donor_idx != -1 and donor_shift == 0 and acceptor_idx == donor_idx + 1 and acceptor_shift == 0:
                intr_lo = min(tx_exons[donor_idx]['end'], tx_exons[acceptor_idx]['end'])
                intr_hi = max(tx_exons[donor_idx]['start'], tx_exons[acceptor_idx]['start'])
                hidden_loss = False
                for site in active_1d:
                    if site['sign'] < 0 and site['delta'] >= sai2_min and intr_lo < site['gPos'] < intr_hi:
                        hidden_loss = True
                        break
                if not hidden_loss:
                    for jl in jxn_losses:
                        if jl['delta'] >= sai2_min and (intr_lo < jl['dPos'] < intr_hi or intr_lo < jl['aPos'] < intr_hi):
                            hidden_loss = True
                            break
                feat = 'Canonical reinforcement (Exon {0}->Exon {1}):'.format(
                    tx_exons[donor_idx]['num'], tx_exons[acceptor_idx]['num']
                )
                opt_label = 'Canonical reinforcement (Exon {0}\u2192{1})'.format(
                    tx_exons[donor_idx]['num'], tx_exons[acceptor_idx]['num']
                )
                if hidden_loss:
                    desc = '{0}:{1}->{2}, 0 bp change on this transcript (unannotated intronic site loss - check alternative isoforms)'.format(
                        chrom, jg['dPos'], jg['aPos']
                    )
                    conseq_main = '0 bp change on this transcript'
                    conseq_note = '(unannotated intronic site loss - check alternative isoforms)'
                else:
                    desc = '{0}:{1}->{2}, 0 bp canonical junction reinforcement'.format(chrom, jg['dPos'], jg['aPos'])
            elif is_exitron:
                ex_num = tx_exons[exitron_idx]['num']
                excised_bp = abs(jg['aPos'] - jg['dPos']) + 1
                net_bp = -excised_bp
                feat = 'Internal exon deletion (Exon {0}):'.format(ex_num)
                opt_label = 'Exon {0} internal deletion ({1} bp, {2})'.format(
                    ex_num, _sai2_signed_int(net_bp), get_short_phase(net_bp)
                )
                desc = '{0}:{1}->{2}, {3} bp intra-exonic splicing within Exon {4}'.format(
                    chrom, jg['dPos'], jg['aPos'], _sai2_signed_int(net_bp), ex_num
                )
                phase_tag = get_phase_tag(net_bp, False)
            elif donor_idx != -1 and acceptor_idx != -1 and acceptor_idx > donor_idx + 1:
                skipped_exons = tx_exons[donor_idx + 1:acceptor_idx]
                del_bp = 0
                skip_targets = []
                for skipped_ex in skipped_exons:
                    skipped_ex['skippedBy'].append(outcome_id)
                    skipped_ex['skipDeltas'].append(jg['delta'])
                    del_bp += skipped_ex['end'] - skipped_ex['start'] + 1
                    if skipped_ex['c5'] is not None:
                        skip_targets.append((skipped_ex['c5'], 'don'))
                    if skipped_ex['c3'] is not None:
                        skip_targets.append((skipped_ex['c3'], 'acc'))
                if skip_targets:
                    if site_delta == '-':
                        site_delta, site_color, site_sub, site_lines = match_1d_site(skip_targets, -1)
                    for target_pos, target_type in skip_targets:
                        if any(
                            s['sign'] == -1 and s['delta'] >= sai2_sub_min
                            and s['type'] == target_type and s['gPos'] == target_pos
                            for s in active_1d
                        ):
                            loss_site_oids.setdefault((target_type, target_pos), set()).add(outcome_id)
                            covered_1d_sites.add((target_type, target_pos, -1))
                donor_net = (donor_shift or 0) + donor_ext_adj
                acceptor_net = (acceptor_shift or 0) + acceptor_ext_adj
                net_bp = donor_net + acceptor_net - del_bp
                if len(skipped_exons) == 1:
                    skip_label = 'Exon {0}'.format(skipped_exons[0]['num'])
                    skip_opt = skip_label
                else:
                    skip_label = 'Exons {0}-{1}'.format(skipped_exons[0]['num'], skipped_exons[-1]['num'])
                    skip_opt = 'Exons {0}\u2013{1}'.format(skipped_exons[0]['num'], skipped_exons[-1]['num'])
                feat_extra = []
                desc_extra = ''
                if donor_net:
                    feat_extra.append("cryptic 5'ss ({0} bp)".format(_sai2_signed_int(donor_net)))
                    desc_extra += ', {0} bp at Exon {1} 5\'ss'.format(
                        _sai2_signed_int(donor_net), tx_exons[donor_idx]['num']
                    )
                if acceptor_net:
                    feat_extra.append("cryptic 3'ss ({0} bp)".format(_sai2_signed_int(acceptor_net)))
                    desc_extra += ', {0} bp at Exon {1} 3\'ss'.format(
                        _sai2_signed_int(acceptor_net), tx_exons[acceptor_idx]['num']
                    )
                if feat_extra:
                    feat = '{0} skipping + {1}:'.format(skip_label, ' + '.join(feat_extra))
                    net_str = ', net {0} bp'.format(_sai2_signed_int(net_bp))
                    opt_label = '{0} skipping + {1} ({2} bp, {3})'.format(
                        skip_opt, ' + '.join(feat_extra), _sai2_signed_int(net_bp), get_short_phase(net_bp)
                    )
                else:
                    feat = '{0} skipping:'.format(skip_label)
                    net_str = ''
                    opt_label = '{0} skipping (-{1} bp, {2})'.format(
                        skip_opt, del_bp, get_short_phase(net_bp)
                    )
                desc = '{0}:{1}->{2}, -{3} bp deletion of {4}{5}{6}'.format(
                    chrom, jg['dPos'], jg['aPos'], del_bp, skip_label, desc_extra, net_str
                )
                if jg['ref'] >= _SAI2_BASAL_WT_MIN:
                    desc += ', basal WT skipping'
                phase_tag = get_phase_tag(
                    net_bp,
                    bool((donor_shift and donor_shift > 0) or (acceptor_shift and acceptor_shift > 0))
                )
            elif donor_idx != -1 and donor_shift == 0 and acceptor_idx == donor_idx + 1 and acceptor_shift:
                ex_num = tx_exons[acceptor_idx]['num']
                shift_bp = acceptor_shift + acceptor_ext_adj
                feat = 'Cryptic 3\'ss (Exon {0}, {1} bp):'.format(ex_num, _sai2_signed_int(shift_bp))
                if shift_bp == 0:
                    opt_label = "Exon {0} 3'ss (0 bp net, cryptic, {1})".format(
                        ex_num, get_short_phase(shift_bp)
                    )
                    desc = '{0}:{1}->{2}, 0 bp net exon length change (extension offset by deletion) at Exon {3} 3\'ss'.format(
                        chrom, jg['dPos'], jg['aPos'], ex_num
                    )
                else:
                    if shift_bp > 0:
                        kind_txt = '+{0} bp exon extension'.format(shift_bp)
                        kind_short = 'extension'
                    else:
                        kind_txt = '{0} bp exon truncation'.format(shift_bp)
                        kind_short = 'truncation'
                    opt_label = "Exon {0} {1} ({2} bp, cryptic 3'ss, {3})".format(
                        ex_num, kind_short, _sai2_signed_int(shift_bp), get_short_phase(shift_bp)
                    )
                    desc = '{0}:{1}->{2}, {3} at Exon {4} 3\'ss'.format(
                        chrom, jg['dPos'], jg['aPos'], kind_txt, ex_num
                    )
                if jg['ref'] >= _SAI2_BASAL_WT_MIN:
                    desc += ', basal WT usage'
                phase_tag = get_phase_tag(shift_bp, bool(acceptor_shift > 0))
            elif acceptor_idx != -1 and acceptor_shift == 0 and donor_idx != -1 and acceptor_idx == donor_idx + 1 and donor_shift:
                ex_num = tx_exons[donor_idx]['num']
                shift_bp = donor_shift + donor_ext_adj
                feat = 'Cryptic 5\'ss (Exon {0}, {1} bp):'.format(ex_num, _sai2_signed_int(shift_bp))
                if shift_bp == 0:
                    opt_label = "Exon {0} 5'ss (0 bp net, cryptic, {1})".format(
                        ex_num, get_short_phase(shift_bp)
                    )
                    desc = '{0}:{1}->{2}, 0 bp net exon length change (extension offset by deletion) at Exon {3} 5\'ss'.format(
                        chrom, jg['dPos'], jg['aPos'], ex_num
                    )
                else:
                    if shift_bp > 0:
                        kind_txt = '+{0} bp exon extension'.format(shift_bp)
                        kind_short = 'extension'
                    else:
                        kind_txt = '{0} bp exon truncation'.format(shift_bp)
                        kind_short = 'truncation'
                    opt_label = "Exon {0} {1} ({2} bp, cryptic 5'ss, {3})".format(
                        ex_num, kind_short, _sai2_signed_int(shift_bp), get_short_phase(shift_bp)
                    )
                    desc = '{0}:{1}->{2}, {3} at Exon {4} 5\'ss'.format(
                        chrom, jg['dPos'], jg['aPos'], kind_txt, ex_num
                    )
                if jg['ref'] >= _SAI2_BASAL_WT_MIN:
                    desc += ', basal WT usage'
                phase_tag = get_phase_tag(shift_bp, bool(donor_shift > 0))
            elif donor_idx != -1 and acceptor_idx == donor_idx + 1 and donor_shift and acceptor_shift:
                donor_net = donor_shift + donor_ext_adj
                acceptor_net = acceptor_shift + acceptor_ext_adj
                net_bp = donor_net + acceptor_net
                feat = 'Dual cryptic 5\'ss/3\'ss (Exon {0}->Exon {1}):'.format(
                    tx_exons[donor_idx]['num'], tx_exons[acceptor_idx]['num']
                )
                opt_label = "Dual cryptic 5'ss/3'ss Exon {0}\u2192{1} (net {2} bp, {3})".format(
                    tx_exons[donor_idx]['num'], tx_exons[acceptor_idx]['num'],
                    _sai2_signed_int(net_bp), get_short_phase(net_bp)
                )
                desc = '{0}:{1}->{2}, {3} bp at Exon {4} 5\'ss and {5} bp at Exon {6} 3\'ss, net {7} bp'.format(
                    chrom, jg['dPos'], jg['aPos'], _sai2_signed_int(donor_net), tx_exons[donor_idx]['num'],
                    _sai2_signed_int(acceptor_net), tx_exons[acceptor_idx]['num'], _sai2_signed_int(net_bp)
                )
                if jg['ref'] >= _SAI2_BASAL_WT_MIN:
                    desc += ', basal WT usage'
                phase_tag = get_phase_tag(net_bp, bool(donor_shift > 0 or acceptor_shift > 0))
            elif d_is_pe and acceptor_idx == -1:
                feat = "Novel 3'ss from Cryptic exon ({0}->{1}):".format(
                    _sai2_signed_int(jg['dDist']), _sai2_signed_int(jg['aDist'])
                )
                desc = '{0}:{1}->{2} (Cryptic exon 5\'ss to unannotated intronic 3\'ss)'.format(
                    chrom, jg['dPos'], jg['aPos']
                )
                conseq_sev = 'low'
            elif a_is_pe and donor_idx == -1:
                feat = "Novel 5'ss to Cryptic exon ({0}->{1}):".format(
                    _sai2_signed_int(jg['dDist']), _sai2_signed_int(jg['aDist'])
                )
                desc = '{0}:{1}->{2} (unannotated intronic 5\'ss to Cryptic exon 3\'ss)'.format(
                    chrom, jg['dPos'], jg['aPos']
                )
                conseq_sev = 'low'
            elif donor_idx != -1 and acceptor_idx == -1:
                ex_num = tx_exons[donor_idx]['num']
                shift_bp = (donor_shift or 0) + donor_ext_adj
                if shift_bp == 0:
                    feat = "Novel 3'ss from Exon {0}:".format(ex_num)
                    desc = '{0}:{1}->{2} (Exon {3} 5\'ss to unannotated 3\'ss)'.format(
                        chrom, jg['dPos'], jg['aPos'], ex_num
                    )
                else:
                    feat = "Novel 3'ss from Exon {0} ({1} bp 5'ss):".format(
                        ex_num, _sai2_signed_int(shift_bp)
                    )
                    desc = '{0}:{1}->{2}, {3} bp at Exon {4} 5\'ss to unannotated 3\'ss'.format(
                        chrom, jg['dPos'], jg['aPos'], _sai2_signed_int(shift_bp), ex_num
                    )
                conseq_sev = 'low'
            elif acceptor_idx != -1 and donor_idx == -1:
                ex_num = tx_exons[acceptor_idx]['num']
                shift_bp = (acceptor_shift or 0) + acceptor_ext_adj
                if shift_bp == 0:
                    feat = "Novel 5'ss to Exon {0}:".format(ex_num)
                    desc = '{0}:{1}->{2} (unannotated 5\'ss to Exon {3} 3\'ss)'.format(
                        chrom, jg['dPos'], jg['aPos'], ex_num
                    )
                else:
                    feat = "Novel 5'ss to Exon {0} ({1} bp 3'ss):".format(
                        ex_num, _sai2_signed_int(shift_bp)
                    )
                    desc = '{0}:{1}->{2}, unannotated 5\'ss to {3} bp at Exon {4} 3\'ss'.format(
                        chrom, jg['dPos'], jg['aPos'], _sai2_signed_int(shift_bp), ex_num
                    )
                conseq_sev = 'low'
            else:
                span_bp = abs(jg['aPos'] - jg['dPos']) + 1
                feat = 'Junction gain ({0}->{1}):'.format(
                    _sai2_signed_int(jg['dDist']), _sai2_signed_int(jg['aDist'])
                )
                desc = '{0}:{1}->{2} (intronic span {3} bp)'.format(chrom, jg['dPos'], jg['aPos'], span_bp)

            covered_1d_sites.add(('don', jg['dPos'], 1))
            covered_1d_sites.add(('acc', jg['aPos'], 1))
            jg_color = get_splice_predictor_color('spliceai2', jg['delta'])
            jg_sub = '(from {0:.2f} to {1:.2f})'.format(jg['ref'], jg['alt'])
            r2_coord = '{0}:{1}->{2}'.format(chrom, jg['dPos'], jg['aPos'])
            r2_short_phase = _short_phase_from_tag(phase_tag)
            if r2_short_phase == 'frameshift':
                conseq_sev = 'high'
            elif r2_short_phase in ('in-frame', 'non-coding'):
                conseq_sev = 'moderate'
            r2_out = {
                'id': outcome_id,
                'feat': feat,
                'optLabel': opt_label or feat.rstrip(':'),
                'jDelta': jg['sTxt'],
                'jColor': jg_color,
                'jSub': jg_sub,
                'jLines': [{'delta': jg['sTxt'], 'color': jg_color, 'sub': jg_sub}],
                'sDelta': site_delta, 'sColor': site_color, 'sSub': site_sub, 'sLines': site_lines,
                'desc': desc,
                'coord': r2_coord,
                'consequence': _split_sai2_desc(r2_coord, desc),
                'conseqSeverity': conseq_sev,
                'phase': phase_tag,
                'shortPhase': r2_short_phase
            }
            if conseq_note:
                r2_out['conseqMain'] = conseq_main
                r2_out['conseqNote'] = conseq_note
                r2_out['conseqNoteSeverity'] = 'warn'
            outcomes.append(r2_out)
            alt_jxns.append({
                'd': jg['dPos'], 'a': jg['aPos'], 'score': jg['alt'],
                'ref': jg['ref'], 'delta': jg['delta'], 'oid': outcome_id,
                'col': arc_color, 'tPref': 0.36 if out_counter == 1 else 0.50, 'desc': feat.rstrip(':')
            })
            if jg['ref'] >= _SAI2_WT_ARC_MIN:
                ref_jxns.append({
                    'd': jg['dPos'], 'a': jg['aPos'], 'score': jg['ref'],
                    'oid': outcome_id, 'tPref': 0.36, 'desc': 'WT {0}'.format(feat.rstrip(':'))
                })

        # ------------------------------------------------------------------
        # Rule 3: lost junctions (JL) in 3 strength tiers with unique IDs l1, l2, ...
        #   - canonical adjacent exons (Exon i -> Exon i+1): shown if delta >= sai2_min
        #   - non-canonical annotated exon pair (e.g. Ex70 -> Ex72): shown if (k == 0 and delta >= sai2_min) or delta >= sai2_mid
        #   - unannotated / intronic endpoint: shown if not echo loss and ((k == 0 and delta >= sai2_min) or delta >= sai2_mid)
        # all 3 raw JL slots always remain visible in full6
        # ------------------------------------------------------------------
        def in_sai2_win(g_coord):
            return -32768 <= (g_coord - pos_int) <= 32767

        canon_lost_donors = set()
        canon_lost_acceptors = set()
        for jl in jxn_losses:
            if jl['delta'] < sai2_min:
                continue
            c_d_idx, c_d_shift = _find_spliceai2_exon_site(
                jl['dPos'], tx_exons, strand, tx_start, tx_end, 'don'
            )
            c_a_idx, c_a_shift = _find_spliceai2_exon_site(
                jl['aPos'], tx_exons, strand, tx_start, tx_end, 'acc'
            )
            if c_d_idx != -1 and c_d_shift == 0 and c_a_idx == c_d_idx + 1 and c_a_shift == 0:
                canon_lost_donors.add(jl['dPos'])
                canon_lost_acceptors.add(jl['aPos'])

        for jl in jxn_losses:
            donor_idx, donor_shift = _find_spliceai2_exon_site(
                jl['dPos'], tx_exons, strand, tx_start, tx_end, 'don'
            )
            acceptor_idx, acceptor_shift = _find_spliceai2_exon_site(
                jl['aPos'], tx_exons, strand, tx_start, tx_end, 'acc'
            )
            site_delta, site_color, site_sub, site_lines = match_1d_site(
                [(jl['dPos'], 'don'), (jl['aPos'], 'acc')], -1
            )
            is_canon = donor_idx != -1 and donor_shift == 0 and acceptor_idx == donor_idx + 1 and acceptor_shift == 0
            is_annot_pair = donor_idx != -1 and donor_shift == 0 and acceptor_idx != -1 and acceptor_shift == 0 and acceptor_idx > donor_idx + 1
            is_echo_loss = False
            if not is_canon and not is_annot_pair:
                if donor_idx == -1 and acceptor_idx != -1 and acceptor_shift == 0 and jl['aPos'] in canon_lost_acceptors:
                    if not any(
                        s['sign'] < 0 and s['delta'] >= sai2_min and s['type'] == 'don' and s['gPos'] == jl['dPos']
                        for s in active_1d
                    ):
                        is_echo_loss = True
                elif acceptor_idx == -1 and donor_idx != -1 and donor_shift == 0 and jl['dPos'] in canon_lost_donors:
                    if not any(
                        s['sign'] < 0 and s['delta'] >= sai2_min and s['type'] == 'acc' and s['gPos'] == jl['aPos']
                        for s in active_1d
                    ):
                        is_echo_loss = True

            extra_note = ''
            if is_canon:
                intr_lo = min(tx_exons[donor_idx]['end'], tx_exons[acceptor_idx]['end'])
                intr_hi = max(tx_exons[donor_idx]['start'], tx_exons[acceptor_idx]['start'])
                has_coupled_gain = False
                for jg in jxn_gains:
                    if jg['delta'] < sai2_min:
                        continue
                    jg_d_idx, _ = _find_spliceai2_exon_site(
                        jg['dPos'], tx_exons, strand, tx_start, tx_end, 'don', abolished_anchors
                    )
                    jg_a_idx, _ = _find_spliceai2_exon_site(
                        jg['aPos'], tx_exons, strand, tx_start, tx_end, 'acc', abolished_anchors
                    )
                    if (
                        jg_d_idx == donor_idx
                        or jg_a_idx == acceptor_idx
                        or intr_lo < jg['dPos'] < intr_hi
                        or intr_lo < jg['aPos'] < intr_hi
                        or (jg_d_idx != -1 and jg_a_idx != -1 and jg_d_idx < donor_idx and jg_a_idx > acceptor_idx)
                    ):
                        has_coupled_gain = True
                        break
                if not has_coupled_gain:
                    don_lost = any(
                        s['sign'] < 0 and s['delta'] >= sai2_sub_min and s['type'] == 'don' and s['gPos'] == jl['dPos']
                        for s in active_1d
                    )
                    acc_lost = any(
                        s['sign'] < 0 and s['delta'] >= sai2_sub_min and s['type'] == 'acc' and s['gPos'] == jl['aPos']
                        for s in active_1d
                    )
                    prev_donor = tx_exons[donor_idx - 1]['c5'] if donor_idx > 0 else None
                    next_acceptor = tx_exons[acceptor_idx + 1]['c3'] if acceptor_idx + 1 < exon_count else None
                    if don_lost and not acc_lost:
                        if donor_idx == 0:
                            extra_note = " (5' terminal exon - exon skipping not possible; possible intron retention or transcript loss)"
                        elif prev_donor is not None and not in_sai2_win(prev_donor):
                            extra_note = ' (flanking canonical site beyond +/-32.7 kb window - skipping not assessable)'
                        else:
                            extra_note = ' (no coupled Top-3 2D junction gain >= {0} within +/-32.7 kb - possible intron retention or transcript loss)'.format(
                                sai2_min_str
                            )
                    elif acc_lost and not don_lost:
                        if acceptor_idx == exon_count - 1:
                            extra_note = " (3' terminal exon - exon skipping not possible; possible intron retention or transcript loss)"
                        elif next_acceptor is not None and not in_sai2_win(next_acceptor):
                            extra_note = ' (flanking canonical site beyond +/-32.7 kb window - skipping not assessable)'
                        else:
                            extra_note = ' (no coupled Top-3 2D junction gain >= {0} within +/-32.7 kb - possible intron retention or transcript loss)'.format(
                                sai2_min_str
                            )
                    elif don_lost and acc_lost:
                        if donor_idx == 0:
                            extra_note = " (5' terminal exon - exon skipping not possible; possible intron retention or transcript loss)"
                        elif acceptor_idx == exon_count - 1:
                            extra_note = " (3' terminal exon - exon skipping not possible; possible intron retention or transcript loss)"
                        elif (prev_donor is not None and not in_sai2_win(prev_donor)) or \
                                (next_acceptor is not None and not in_sai2_win(next_acceptor)):
                            extra_note = ' (flanking canonical site beyond +/-32.7 kb window - skipping not assessable)'
                        else:
                            extra_note = ' (no coupled Top-3 2D junction gain >= {0} within +/-32.7 kb - possible intron retention or transcript loss)'.format(
                                sai2_min_str
                            )
                    else:
                        if (prev_donor is not None and not in_sai2_win(prev_donor)) or \
                                (next_acceptor is not None and not in_sai2_win(next_acceptor)):
                            extra_note = ' (flanking canonical site beyond +/-32.7 kb window - skipping not assessable)'
                        elif donor_idx == 0:
                            extra_note = " (5' terminal exon - exon skipping not possible; possible intron retention or transcript loss)"
                        elif acceptor_idx == exon_count - 1:
                            extra_note = " (3' terminal exon - exon skipping not possible; possible intron retention or transcript loss)"
                        else:
                            extra_note = ' (no coupled Top-3 2D junction gain >= {0} within +/-32.7 kb - possible intron retention or transcript loss)'.format(
                                sai2_min_str
                            )

            if is_canon:
                feat = 'Canonical loss (Exon {0}->Exon {1}):'.format(
                    tx_exons[donor_idx]['num'], tx_exons[acceptor_idx]['num']
                )
                opt_label = 'Canonical junction loss (Exon {0}\u2192{1})'.format(
                    tx_exons[donor_idx]['num'], tx_exons[acceptor_idx]['num']
                )
                show_in_outcomes = jl['delta'] >= sai2_min
            elif is_annot_pair:
                feat = 'Non-canonical junction loss (Exon {0}->Exon {1}):'.format(
                    tx_exons[donor_idx]['num'], tx_exons[acceptor_idx]['num']
                )
                opt_label = 'Non-canonical junction loss (Exon {0}\u2192{1})'.format(
                    tx_exons[donor_idx]['num'], tx_exons[acceptor_idx]['num']
                )
                show_in_outcomes = (jl['k'] == 0 and jl['delta'] >= sai2_min) or jl['delta'] >= sai2_mid
            else:
                feat = 'Unannotated junction loss ({0}->{1}):'.format(
                    _sai2_signed_int(jl['dDist']), _sai2_signed_int(jl['aDist'])
                )
                opt_label = 'Unannotated junction loss ({0}\u2192{1})'.format(
                    _sai2_signed_int(jl['dDist']), _sai2_signed_int(jl['aDist'])
                )
                show_in_outcomes = (not is_echo_loss) and (
                    (jl['k'] == 0 and jl['delta'] >= sai2_min) or jl['delta'] >= sai2_mid
                )

            loss_id = ''
            if show_in_outcomes:
                loss_counter += 1
                loss_id = 'l{0}'.format(loss_counter)
                covered_1d_sites.add(('don', jl['dPos'], -1))
                covered_1d_sites.add(('acc', jl['aPos'], -1))
                jl_color = get_splice_predictor_color('spliceai2', jl['delta'])
                jl_sub = '(from {0:.2f} to {1:.2f})'.format(jl['ref'], jl['alt'])
                r3_coord = '{0}:{1}->{2}'.format(chrom, jl['dPos'], jl['aPos'])
                r3_main = 'from {0:.2f} to {1:.2f}'.format(jl['ref'], jl['alt'])
                r3_note = extra_note.strip()
                r3_conseq = 'from {0:.2f} to {1:.2f}{2}'.format(jl['ref'], jl['alt'], extra_note)
                is_r3_abolished = bool(
                    is_canon and is_canonical_abolition(jl['ref'], jl['alt'], jl['delta'])
                )
                r3_sev = 'abolition' if is_r3_abolished else ('moderate' if (is_canon and r3_note) else 'neutral')
                r3_out = {
                    'id': loss_id,
                    'feat': feat,
                    'optLabel': opt_label,
                    'jDelta': jl['sTxt'],
                    'jColor': jl_color,
                    'jSub': jl_sub,
                    'jLines': [{'delta': jl['sTxt'], 'color': jl_color, 'sub': jl_sub}],
                    'sDelta': site_delta, 'sColor': site_color, 'sSub': site_sub, 'sLines': site_lines,
                    'desc': '{0}, {1}'.format(r3_coord, r3_conseq),
                    'coord': r3_coord,
                    'consequence': r3_conseq,
                    'conseqSeverity': r3_sev,
                    'shortPhase': ''
                }
                if r3_note:
                    r3_out['conseqMain'] = r3_main
                    r3_out['conseqNote'] = r3_note
                    r3_out['conseqNoteSeverity'] = 'moderate' if is_canon else 'neutral'
                outcomes.append(r3_out)
            jl['oid'] = loss_id
            jl['shortDesc'] = feat.rstrip(':')
            loss_key_map.setdefault((jl['dPos'], jl['aPos']), jl)

        # compute linear-usage ALT exon height scaling ONLY for skipped exons or exons losing both flanking junctions
        # flanking anchor exons stay at 1.0; cubing cancels max_gene_count on SpliceAI2's u^(1/3) junction scale
        for idx, exon in enumerate(tx_exons):
            in_jl = loss_key_map.get((tx_exons[idx - 1]['c5'], exon['c3'])) if idx > 0 else None
            out_jl = loss_key_map.get((exon['c5'], tx_exons[idx + 1]['c3'])) if idx + 1 < exon_count else None
            both_flanks_lost = bool(
                in_jl and out_jl and in_jl['delta'] >= sai2_min and out_jl['delta'] >= sai2_min
            )
            if not exon['skipDeltas'] and not both_flanks_lost:
                continue
            side_retentions = []
            if in_jl and in_jl['ref'] >= _SAI2_RETENTION_REF_MIN:
                in_ratio = (max(in_jl['alt'], exon['maxInGain']) / in_jl['ref']) ** 3
                side_retentions.append(min(1.0, in_ratio))
            if out_jl and out_jl['ref'] >= _SAI2_RETENTION_REF_MIN:
                out_ratio = (max(out_jl['alt'], exon['maxOutGain']) / out_jl['ref']) ** 3
                side_retentions.append(min(1.0, out_ratio))
            if side_retentions:
                exon['altScale'] = round(max(_SAI2_EXON_MIN_HEIGHT_SCALE, min(1.0, max(side_retentions))), 3)
                if both_flanks_lost and exon['altScale'] < 0.999:
                    for flank_jl in (in_jl, out_jl):
                        f_oid = flank_jl.get('oid') if flank_jl else ''
                        if f_oid and f_oid not in exon['lostBy']:
                            exon['lostBy'].append(f_oid)

        # ------------------------------------------------------------------
        # Rule 4: 1D fallback when dominant 1D site (delta >= sai2_min) is not covered by any emitted 2D outcome
        # ------------------------------------------------------------------
        top_1d_covered = bool(
            top_1d is not None and (top_1d['type'], top_1d['gPos'], top_1d['sign']) in covered_1d_sites
        )
        if top_1d is not None and top_1d['delta'] >= sai2_min and (not outcomes or not top_1d_covered):
            label_map = {
                'DG': '1D Donor gain:', 'DL': '1D Donor loss:',
                'AG': '1D Acceptor gain:', 'AL': '1D Acceptor loss:'
            }
            if top_1d['sign'] > 0:
                out_counter += 1
                r4_oid = 'o{0}'.format(out_counter)
            else:
                loss_counter += 1
                r4_oid = 'l{0}'.format(loss_counter)
            rule4_1d_bind = (top_1d['type'], top_1d['gPos'], top_1d['sign'], r4_oid)
            top_1d_outside = bool(exon_count > 0 and (top_1d['gPos'] < tx_start or top_1d['gPos'] > tx_end))
            r4_intra_ins = bool(top_1d['sign'] > 0 and is_intra_insertion(top_1d['dist'], top_1d['ref']))
            r4_ex_note = ''
            e_idx = -1
            e_shift = None
            if top_1d_outside:
                r4_ex_note = ' (outside transcript span {0}:{1}-{2})'.format(chrom, tx_start, tx_end)
            elif r4_intra_ins:
                r4_ex_note = ' (at/within insertion; exact bp unresolved in TSV)'
            else:
                e_idx, e_shift = _find_spliceai2_exon_site(
                    top_1d['gPos'], tx_exons, strand, tx_start, tx_end, top_1d['type'], abolished_anchors
                )
                if e_idx != -1:
                    rule4_exon_idx = e_idx
                    e_num = tx_exons[e_idx]['num']
                    site_lbl = "5'ss" if top_1d['type'] == 'don' else "3'ss"
                    if e_shift == 0:
                        r4_ex_note = ' (Exon {0} canonical {1})'.format(e_num, site_lbl)
                    else:
                        r4_ex_note = ' (Exon {0} {1}, {2} bp)'.format(
                            e_num, site_lbl, _sai2_signed_int(e_shift)
                        )
            partner_pos = None
            partner_lbl = 'acceptor' if top_1d['type'] == 'don' else 'donor'
            if e_idx != -1:
                if top_1d['type'] == 'don' and e_idx + 1 < exon_count:
                    partner_pos = tx_exons[e_idx + 1]['c3']
                elif top_1d['type'] == 'acc' and e_idx > 0:
                    partner_pos = tx_exons[e_idx - 1]['c5']
            elif not top_1d_outside and not r4_intra_ins and exon_count > 1:
                for idx in range(exon_count - 1):
                    intr_lo = min(tx_exons[idx]['end'], tx_exons[idx + 1]['end'])
                    intr_hi = max(tx_exons[idx]['start'], tx_exons[idx + 1]['start'])
                    if intr_lo < top_1d['gPos'] < intr_hi:
                        if top_1d['type'] == 'don':
                            partner_pos = tx_exons[idx + 1]['c3']
                        else:
                            partner_pos = tx_exons[idx]['c5']
                        break
            has_suppressed_jl = bool(
                top_1d['sign'] < 0 and any(
                    jl['delta'] >= sai2_min and not jl.get('oid') and (
                        (top_1d['type'] == 'don' and jl['dPos'] == top_1d['gPos']) or
                        (top_1d['type'] == 'acc' and jl['aPos'] == top_1d['gPos'])
                    )
                    for jl in jxn_losses
                )
            )
            if partner_pos is not None and not in_sai2_win(partner_pos):
                r4_reason = '(partner canonical {0} beyond +/-32.7 kb window - 2D junction not assessable)'.format(
                    partner_lbl
                )
            elif has_suppressed_jl:
                r4_reason = '(coupled 2D junction loss below primary outcome threshold - see full SpliceAI2 table)'
            else:
                r4_reason = '(no coupled Top-3 2D junction delta >= {0})'.format(sai2_min_str)
            r4_s_color = get_splice_predictor_color('spliceai2', top_1d['delta'])
            r4_s_sub = '({0}, {1})'.format(top_1d['short'], _sai2_bp_offset(top_1d['dist']))
            r4_coord = '{0}:{1}'.format(chrom, top_1d['gPos'])
            is_r4_canon_abolished = bool(
                top_1d['sign'] < 0
                and not top_1d_outside
                and e_idx != -1
                and e_shift == 0
                and is_canonical_abolition(top_1d['ref'], top_1d['alt'], top_1d['delta'])
            )
            if is_r4_canon_abolished:
                r4_main = 'from {0:.2f} to {1:.2f}{2}'.format(top_1d['ref'], top_1d['alt'], r4_ex_note)
                r4_note = r4_reason
            else:
                r4_main = 'from {0:.2f} to {1:.2f}'.format(top_1d['ref'], top_1d['alt'])
                r4_note = '{0} {1}'.format(r4_ex_note.strip(), r4_reason).strip()
            r4_conseq = 'from {0:.2f} to {1:.2f}{2} {3}'.format(
                top_1d['ref'], top_1d['alt'], r4_ex_note, r4_reason
            )
            if top_1d_outside:
                r4_sev = 'neutral'
                r4_note_sev = 'neutral'
            elif is_r4_canon_abolished:
                r4_sev = 'abolition'
                r4_note_sev = 'moderate'
            elif e_idx != -1 or r4_intra_ins:
                r4_sev = 'moderate'
                r4_note_sev = 'moderate'
            else:
                r4_sev = 'low'
                r4_note_sev = 'low'
            r4_outcome = {
                'id': r4_oid,
                'feat': label_map.get(top_1d['short'], '1D {0}:'.format(top_1d['short'])),
                'jDelta': '-', 'jColor': None, 'jSub': '', 'jLines': [],
                'sDelta': top_1d['sTxt'],
                'sColor': r4_s_color,
                'sSub': r4_s_sub,
                'sLines': [{'delta': top_1d['sTxt'], 'color': r4_s_color, 'sub': r4_s_sub}],
                'desc': '{0}, {1}'.format(r4_coord, r4_conseq),
                'coord': r4_coord,
                'consequence': r4_conseq,
                'conseqSeverity': r4_sev,
                'conseqNoteSeverity': r4_note_sev,
                'conseqMain': r4_main,
                'conseqNote': r4_note,
                'shortPhase': ''
            }
            max_2d_delta = 0.0
            for out_item in outcomes:
                try:
                    max_2d_delta = max(max_2d_delta, abs(float(out_item['jDelta'])))
                except (TypeError, ValueError):
                    # ignore non-numeric '-' 2D delta placeholders
                    continue
            if outcomes and top_1d['delta'] > max_2d_delta:
                outcomes.insert(0, r4_outcome)
            else:
                outcomes.append(r4_outcome)

    # step 2: compute active outcome bounds, enclosing flanking exons, and contiguous local_exons
    outcome_coords = [var_start, var_end]
    for jx in alt_jxns + ref_jxns:
        if jx.get('oid'):
            outcome_coords.append(jx['d'])
            outcome_coords.append(jx['a'])
    for jl in jxn_losses:
        if jl.get('oid'):
            outcome_coords.append(jl['dPos'])
            outcome_coords.append(jl['aPos'])
    for pe in pseudo_exons:
        outcome_coords.append(pe['start'])
        outcome_coords.append(pe['end'])
    if rule4_1d_bind is not None:
        outcome_coords.append(rule4_1d_bind[1])
    min_act = min(outcome_coords)
    max_act = max(outcome_coords)

    # identify exons enclosing or flanking the variant on either strand
    ov_indices = [idx for idx, ex in enumerate(tx_exons) if ex['end'] >= var_start and ex['start'] <= var_end]
    enclosing_indices = set(ov_indices)
    neighbor_req = set()
    if ov_indices:
        if min(ov_indices) - 1 >= 0:
            neighbor_req.add(min(ov_indices) - 1)
        if max(ov_indices) + 1 < exon_count:
            neighbor_req.add(max(ov_indices) + 1)
    else:
        best_left_idx = None
        best_right_idx = None
        for idx, ex in enumerate(tx_exons):
            if ex['end'] < var_start:
                if best_left_idx is None or ex['end'] > tx_exons[best_left_idx]['end']:
                    best_left_idx = idx
            if ex['start'] > var_end:
                if best_right_idx is None or ex['start'] < tx_exons[best_right_idx]['start']:
                    best_right_idx = idx
        if best_left_idx is not None:
            enclosing_indices.add(best_left_idx)
            neighbor_req.add(best_left_idx)
        if best_right_idx is not None:
            enclosing_indices.add(best_right_idx)
            neighbor_req.add(best_right_idx)

    # collect exons overlapping active outcome span (including extensions) and build contiguous local_exons
    outcome_exon_indices = []
    for idx, ex in enumerate(tx_exons):
        ex_lo = min([ex['start']] + [e['start'] for e in ex.get('exts', [])])
        ex_hi = max([ex['end']] + [e['end'] for e in ex.get('exts', [])])
        if ex_hi >= min_act - 5 and ex_lo <= max_act + 5:
            outcome_exon_indices.append(idx)
    if rule4_exon_idx != -1 and rule4_exon_idx not in outcome_exon_indices:
        outcome_exon_indices.append(rule4_exon_idx)

    req_indices = set(outcome_exon_indices) | enclosing_indices | neighbor_req
    for idx, ex in enumerate(tx_exons):
        if ex['end'] >= pos_int - 45000 and ex['start'] <= pos_int + 45000:
            req_indices.add(idx)

    min_req = None
    max_req = None
    if req_indices:
        min_req = min(req_indices)
        max_req = max(req_indices)
        local_exons = tx_exons[min_req:max_req + 1]
    elif tx_exons:
        nearest = sorted(
            range(exon_count),
            key=lambda i: min(abs(tx_exons[i]['start'] - pos_int), abs(tx_exons[i]['end'] - pos_int))
        )[:4]
        min_req = min(nearest)
        max_req = max(nearest)
        local_exons = tx_exons[min_req:max_req + 1]
    else:
        local_exons = []

    # populate canonical junctions across contiguous local_exons for Sashimi anatomical context
    # measured losses use real TSV scores; unchanged RefSeq junctions are marked unmeasured (no fake 0.95)
    gained_pairs = set((jx['d'], jx['a']) for jx in alt_jxns)
    ref_pairs = set((jx['d'], jx['a']) for jx in ref_jxns)
    emitted_loss_pairs = set()
    if not is_oob_guard and min_req is not None and max_req is not None:
        for idx in range(min_req, max_req):
            donor_canon = tx_exons[idx]['c5']
            acceptor_canon = tx_exons[idx + 1]['c3']
            canon_pair = (donor_canon, acceptor_canon)
            jl = loss_key_map.get(canon_pair)
            canon_label = 'Canonical Exon {0}->Exon {1}'.format(
                tx_exons[idx]['num'], tx_exons[idx + 1]['num']
            )
            already_gained = canon_pair in gained_pairs
            if jl is not None:
                loss_id = jl.get('oid', '')
                emitted_loss_pairs.add(canon_pair)
                if canon_pair not in ref_pairs:
                    ref_jxns.append({
                        'd': donor_canon, 'a': acceptor_canon, 'score': jl['ref'], 'oid': loss_id,
                        'tPref': 0.65, 'desc': 'WT {0}'.format(canon_label)
                    })
                    ref_pairs.add(canon_pair)
                if not already_gained:
                    if jl['alt'] >= _SAI2_ARC_VISIBLE_MIN:
                        alt_jxns.append({
                            'd': donor_canon, 'a': acceptor_canon, 'score': jl['alt'], 'ref': jl['ref'],
                            'delta': -jl['delta'], 'oid': loss_id, 'col': '#2b6cb0',
                            'tPref': 0.65, 'desc': canon_label
                        })
                    elif loss_id:
                        # greyed-out dashed arc rendered in Mutant (ALT) for complete/abolished loss
                        alt_jxns.append({
                            'd': donor_canon, 'a': acceptor_canon, 'score': jl['alt'], 'ref': jl['ref'],
                            'delta': -jl['delta'], 'oid': loss_id, 'col': '#94a3b8',
                            'lostGhost': True, 'tPref': 0.65, 'desc': canon_label
                        })
                    else:
                        # sub-threshold canonical JL drop (< 0.02): still emit scored canonical context arc
                        alt_jxns.append({
                            'd': donor_canon, 'a': acceptor_canon, 'score': jl['alt'], 'ref': jl['ref'],
                            'delta': -jl['delta'], 'oid': '', 'col': '#2b6cb0',
                            'tPref': 0.65, 'desc': canon_label
                        })
            elif not already_gained:
                ref_jxns.append({
                    'd': donor_canon, 'a': acceptor_canon, 'score': None, 'oid': '',
                    'unmeasured': True, 'desc': 'Annotated RefSeq junction ({0})'.format(canon_label)
                })
                alt_jxns.append({
                    'd': donor_canon, 'a': acceptor_canon, 'score': None, 'oid': '',
                    'unmeasured': True, 'desc': 'Annotated RefSeq junction ({0})'.format(canon_label)
                })

    # emit WT + residual/lost arcs for retained non-canonical or unannotated losses so SVG filtering never blanks
    for jl in jxn_losses:
        loss_id = jl.get('oid')
        jl_pair = (jl['dPos'], jl['aPos'])
        if loss_id and jl_pair not in gained_pairs and jl_pair not in emitted_loss_pairs:
            loss_desc = jl.get('shortDesc', 'Junction')
            if jl_pair not in ref_pairs:
                ref_jxns.append({
                    'd': jl['dPos'], 'a': jl['aPos'], 'score': jl['ref'], 'oid': loss_id,
                    'tPref': 0.58, 'desc': 'WT {0}'.format(loss_desc)
                })
                ref_pairs.add(jl_pair)
            if jl['alt'] >= _SAI2_ARC_VISIBLE_MIN:
                alt_jxns.append({
                    'd': jl['dPos'], 'a': jl['aPos'], 'score': jl['alt'], 'ref': jl['ref'],
                    'delta': -jl['delta'], 'oid': loss_id, 'col': '#64748b',
                    'tPref': 0.58, 'desc': loss_desc
                })
            else:
                alt_jxns.append({
                    'd': jl['dPos'], 'a': jl['aPos'], 'score': jl['alt'], 'ref': jl['ref'],
                    'delta': -jl['delta'], 'oid': loss_id, 'col': '#94a3b8',
                    'lostGhost': True, 'tPref': 0.58, 'desc': loss_desc
                })
            emitted_loss_pairs.add(jl_pair)

    # map each genomic (type, pos) endpoint to all outcome IDs (o1.., l1..) that use that splice site
    site_oids = {}

    def bind_site_oid(site_type, g_pos, outcome_id):
        if outcome_id:
            site_oids.setdefault((site_type, g_pos), set()).add(outcome_id)

    for jx in alt_jxns + ref_jxns:
        jx_oid = jx.get('oid')
        if jx_oid and not jx.get('unmeasured'):
            bind_site_oid('don', jx['d'], jx_oid)
            bind_site_oid('acc', jx['a'], jx_oid)

    # build 1D sites strictly from real TSV signals (keyed by (type, gPos, sign) so insertions keep both DG and DL)
    # unscored canonical RefSeq boundaries are added as unmeasured ticks rendered below 0.0 (zero fake 0.95 bars)
    real_site_map = {}
    for site in active_1d:
        site_key = (site['type'], site['gPos'], site['sign'])
        if site_key not in real_site_map or site['delta'] > real_site_map[site_key]['delta']:
            oids_set = set(site_oids.get((site['type'], site['gPos']), set()))
            if site['sign'] == -1:
                oids_set.update(loss_site_oids.get((site['type'], site['gPos']), set()))
            if rule4_1d_bind is not None and site_key == rule4_1d_bind[:3]:
                oids_set.add(rule4_1d_bind[3])
            real_site_map[site_key] = {
                'pos': site['gPos'], 'type': site['type'], 'sign': site['sign'],
                'delta': site['delta'], 'signed': site['signed'],
                'ref': site['ref'], 'alt': site['alt'],
                'oids': sorted(oids_set)
            }

    measured_pairs = set()
    sites_1d = []
    for item in real_site_map.values():
        measured_pairs.add((item['type'], item['pos']))
        sites_1d.append({
            'pos': item['pos'], 'type': item['type'],
            'ref': item['ref'], 'alt': item['alt'],
            'delta': item['signed'], 'oids': item['oids']
        })
    for exon in local_exons:
        if exon['c5'] is not None and ('don', exon['c5']) not in measured_pairs:
            sites_1d.append({
                'pos': exon['c5'], 'type': 'don', 'unmeasured': True, 'exon': exon['num'],
                'oids': sorted(site_oids.get(('don', exon['c5']), set()))
            })
        if exon['c3'] is not None and ('acc', exon['c3']) not in measured_pairs:
            sites_1d.append({
                'pos': exon['c3'], 'type': 'acc', 'unmeasured': True, 'exon': exon['num'],
                'oids': sorted(site_oids.get(('acc', exon['c3']), set()))
            })

    # compute coreRegion (exact unpadded exon/outcome span) and autoRegion (with 6% genomic padding)
    auto_exon_indices = set(enclosing_indices) | set(outcome_exon_indices)
    if len(auto_exon_indices) == 1 and len(local_exons) > 1 and min_req is not None:
        only_idx = next(iter(auto_exon_indices))
        cand_indices = [c for c in (only_idx - 1, only_idx + 1) if min_req <= c <= max_req]
        if cand_indices:
            best_cand = min(
                cand_indices,
                key=lambda c: min(abs(tx_exons[c]['start'] - pos_int), abs(tx_exons[c]['end'] - pos_int))
            )
            auto_exon_indices.add(best_cand)

    for idx in auto_exon_indices:
        ex = tx_exons[idx]
        ex_lo = min([ex['start']] + [e['start'] for e in ex.get('exts', [])])
        ex_hi = max([ex['end']] + [e['end'] for e in ex.get('exts', [])])
        min_act = min(min_act, ex_lo)
        max_act = max(max_act, ex_hi)
    for pe in pseudo_exons:
        min_act = min(min_act, pe['start'])
        max_act = max(max_act, pe['end'])

    core_region = [min_act, max_act]
    pad_bp = max(450, int(round((max_act - min_act) * 0.06)))
    auto_region = [min_act - pad_bp, max_act + pad_bp]

    if local_exons:
        full_lo = min(auto_region[0], min(ex['start'] for ex in local_exons) - 600)
        full_hi = max(auto_region[1], max(ex['end'] for ex in local_exons) + 600)
    else:
        full_lo = min(auto_region[0], pos_int - 1100)
        full_hi = max(auto_region[1], pos_int + 1100)

    all_exons = sorted(local_exons + pseudo_exons, key=lambda ex: ex['start'])
    clean_exons = []
    for exon in all_exons:
        item = {'num': exon['num'], 'start': exon['start'], 'end': exon['end'], 'cds': exon['cds']}
        if exon.get('pseudo'):
            item['pseudo'] = True
            item['oid'] = exon['oid']
            item['col'] = exon['col']
            item['wt'] = exon['wt']
            item['alt'] = exon['alt']
            if 'bp' in exon:
                item['bp'] = exon['bp']
        else:
            if exon.get('altScale', 1.0) < 0.999:
                item['altScale'] = exon['altScale']
            if exon.get('skippedBy'):
                item['skippedBy'] = exon['skippedBy']
            if exon.get('lostBy'):
                item['lostBy'] = exon['lostBy']
            if exon.get('exts'):
                item['exts'] = [
                    {
                        'start': e['start'], 'end': e['end'],
                        'oid': e['oid'], 'bp': e['bp'], 'score': e['score']
                    }
                    for e in exon['exts']
                ]
            if exon.get('truncs'):
                item['truncs'] = [
                    {
                        'start': t['start'], 'end': t['end'],
                        'oid': t['oid'], 'bp': t['bp']
                    }
                    for t in exon['truncs']
                ]
        clean_exons.append(item)

    slim_outcomes = []
    for out_item in outcomes:
        full_desc = out_item['desc']
        if out_item.get('phase'):
            full_desc = '{0} ({1})'.format(full_desc, out_item['phase'])
        slim_outcomes.append({
            'id': out_item['id'],
            'feat': out_item['feat'],
            'optLabel': out_item.get('optLabel', out_item['feat'].rstrip(':')),
            'jDelta': out_item['jDelta'],
            'sDelta': out_item.get('sDelta', '-'),
            'jSub': out_item['jSub'],
            'desc': full_desc
        })
    plot_data = {
        'chrom': chrom,
        'pos': pos_int,
        'ref': ref_seq.upper(),
        'alt': alt_seq.upper(),
        'strand': strand,
        'cName': c_name or '{0}:{1}{2}>{3}'.format(chrom, pos_int, ref_seq, alt_seq),
        'coreRegion': core_region,
        'autoRegion': auto_region,
        'fullRegion': [full_lo, full_hi],
        'exons': clean_exons,
        'outcomes': slim_outcomes,
        'altJxns': alt_jxns,
        'refJxns': ref_jxns,
        'sites1D': sites_1d,
        'minDelta': sai2_min
    }

    return {
        'chrom': chrom,
        'pos': pos_int,
        'strand': strand,
        'cName': plot_data['cName'],
        'top1DTag': top_1d_tag,
        'summary': summary,
        'zeroDefault': summary == 0.0 and not jxn_gains and not jxn_losses,
        'autoRegion': plot_data['autoRegion'],
        'fullRegion': plot_data['fullRegion'],
        'exons': clean_exons,
        'outcomes': outcomes,
        'full6': full6,
        'altJxns': alt_jxns,
        'refJxns': ref_jxns,
        'sites1D': sites_1d,
        'plotData': plot_data
    }


def _build_sai2_tx_anchors(vv_tx_info, strand):
    # build STAR 1-based closed intron anchors (c5 donor, c3 acceptor) and UTR-invariant (c3, c5) exon signatures
    raw_exons = sorted(vv_tx_info['exons'], key=lambda ex: ex['num'])
    tx_start = int(vv_tx_info.get('tx_start', min(ex['start'] for ex in raw_exons)))
    tx_end = int(vv_tx_info.get('tx_end', max(ex['end'] for ex in raw_exons)))
    exon_count = len(raw_exons)
    exons = []
    donors = {}
    acceptors = {}
    exon_sigs = set()
    for idx, ex in enumerate(raw_exons):
        c5 = None
        if idx < exon_count - 1:
            c5 = ex['end'] + 1 if strand == '+' else ex['start'] - 1
        c3 = None
        if idx > 0:
            c3 = ex['start'] - 1 if strand == '+' else ex['end'] + 1
        ex_item = {
            'num': ex['num'],
            'start': ex['start'],
            'end': ex['end'],
            'c3': c3,
            'c5': c5
        }
        exons.append(ex_item)
        if c5 is not None:
            donors[c5] = ex_item
        if c3 is not None:
            acceptors[c3] = ex_item
        exon_sigs.add((c3, c5))
    canon_jxns = set()
    for idx in range(exon_count - 1):
        canon_jxns.add((exons[idx]['c5'], exons[idx + 1]['c3']))
    return {
        'exons': exons,
        'tx_start': tx_start,
        'tx_end': tx_end,
        'donors': donors,
        'acceptors': acceptors,
        'exon_sigs': exon_sigs,
        'canon_jxns': canon_jxns
    }


def find_spliceai2_alt_transcripts(
    record, pos, ref, alt, strand, curr_tx_info, alt_tx_map,
    current_transcript=None, gene_symbol=None,
    transcript_road_signs=None, other_ids=None,
    md_canonical_refseqs=None, min_delta=None, max_transcripts=5
):
    # identify alternative NM_ transcripts with distinct strong (>= 0.25) SpliceAI2 splicing impact
    if not isinstance(record, list) or len(record) < 84:
        return []
    if strand not in ('+', '-'):
        return []
    if not isinstance(curr_tx_info, dict) or not curr_tx_info.get('exons'):
        return []
    if not isinstance(alt_tx_map, dict) or not alt_tx_map:
        return []
    try:
        pos_int = int(pos)
    except (TypeError, ValueError):
        return []

    threshold = float(predictor_thresholds.get('spliceai2_mid', 0.25)) if min_delta is None else float(min_delta)
    ref_seq = str(ref or '')
    alt_seq = str(alt or '')
    var_start = pos_int
    var_end = pos_int + max(1, len(ref_seq)) - 1
    indel_delta = len(alt_seq) - len(ref_seq)

    def is_intra_insertion(dist_val, ref_score):
        return indel_delta > 0 and dist_val == (len(ref_seq) - 1) and ref_score == 0.0

    def short_phase(nt_delta):
        return 'in-frame' if abs(nt_delta) % 3 == 0 else 'frameshift'

    def sig_sort_key(sig):
        return tuple(-1 if val is None else val for val in sig)

    _, active_1d, _, jxn_gains, jxn_losses = _decode_spliceai2_blocks(record, pos_int)

    strong_jxns = []
    for jxn in jxn_gains + jxn_losses:
        if jxn['delta'] < threshold:
            continue
        if jxn['sign'] > 0 and (
            is_intra_insertion(jxn['dDist'], jxn['ref']) or
            is_intra_insertion(jxn['aDist'], jxn['ref'])
        ):
            continue
        strong_jxns.append(jxn)

    strong_1d_sites = [
        site for site in active_1d
        if site['delta'] >= threshold and not (
            site['sign'] > 0 and is_intra_insertion(site['dist'], site['ref'])
        )
    ]
    if not strong_jxns and not strong_1d_sites:
        return []

    curr = _build_sai2_tx_anchors(curr_tx_info, strand)

    # map same-gene variants already annotated in MobiDetails (dict and psycopg2 DictRow compatible)
    same_gene_other_map = {}
    for row in (other_ids or ()):
        if row and 'refseq' in row:
            if not gene_symbol or ('gene_symbol' in row and row['gene_symbol'] == gene_symbol):
                same_gene_other_map[row['refseq']] = row

    canon_set = set(md_canonical_refseqs or ())
    best_by_geom = {}

    for alt_refseq, alt_tx_info in alt_tx_map.items():
        if alt_refseq == current_transcript or \
                not isinstance(alt_refseq, str) or \
                not alt_refseq.startswith('NM_'):
            continue
        if not isinstance(alt_tx_info, dict) or len(alt_tx_info.get('exons') or []) < 2:
            continue

        alt_a = _build_sai2_tx_anchors(alt_tx_info, strand)
        if var_end < alt_a['tx_start'] or var_start > alt_a['tx_end']:
            continue
        alt_abolished = _get_spliceai2_abolished_anchors(
            alt_a['exons'], active_1d, jxn_losses, var_start, var_end
        )
        matched_site_sigs = set()
        affected_exon_sigs = set()
        events = []
        max_delta = 0.0

        # Evaluate 2D junctions against Triggers (a) and (b1)-(b4)
        for jxn in strong_jxns:
            j_had_b_event = False
            d_idx, d_shift = _find_spliceai2_exon_site(
                jxn['dPos'], alt_a['exons'], strand, alt_a['tx_start'], alt_a['tx_end'], 'don', alt_abolished
            )
            a_idx, a_shift = _find_spliceai2_exon_site(
                jxn['aPos'], alt_a['exons'], strand, alt_a['tx_start'], alt_a['tx_end'], 'acc', alt_abolished
            )

            # Trigger (b1): skipped exon(s) on NM_alt whose (c3, c5) signature differs from NM_curr
            if d_idx != -1 and a_idx != -1 and a_idx > d_idx + 1:
                skipped_exons = alt_a['exons'][d_idx + 1:a_idx]
                diff_skipped = [
                    ex for ex in skipped_exons
                    if (ex['c3'], ex['c5']) not in curr['exon_sigs']
                ]
                if diff_skipped:
                    j_had_b_event = True
                    if jxn['delta'] > max_delta:
                        max_delta = jxn['delta']
                    for ex in diff_skipped:
                        affected_exon_sigs.add(('skip', ex['c3'], ex['c5']))
                    skip_bp = sum(ex['end'] - ex['start'] + 1 for ex in skipped_exons)
                    if len(skipped_exons) == 1:
                        skip_label = 'Exon {0}'.format(skipped_exons[0]['num'])
                    else:
                        skip_label = 'Exons {0}-{1}'.format(
                            skipped_exons[0]['num'], skipped_exons[-1]['num']
                        )
                    if jxn['sign'] > 0:
                        ev_desc = '{0} skipping (-{1} bp, {2}; {3} {4})'.format(
                            skip_label, skip_bp, short_phase(skip_bp), jxn['short'], jxn['sTxt']
                        )
                    else:
                        ev_desc = 'Loss of {0} skipping ({1} {2})'.format(
                            skip_label, jxn['short'], jxn['sTxt']
                        )
                    events.append((
                        jxn['delta'], 2,
                        'b1_{0}_{1}'.format(skipped_exons[0]['num'], skipped_exons[-1]['num']),
                        ev_desc
                    ))

            # Trigger (b2): cryptic/shifted exon boundary on an exon with distinct (c3, c5) geometry
            if d_idx != -1 and d_shift:
                d_ex = alt_a['exons'][d_idx]
                if (d_ex['c3'], d_ex['c5']) not in curr['exon_sigs']:
                    j_had_b_event = True
                    if jxn['delta'] > max_delta:
                        max_delta = jxn['delta']
                    affected_exon_sigs.add(('shift_don', d_ex['c3'], d_ex['c5']))
                    d_net_shift = d_shift
                    if d_shift > 0 and jxn['sign'] > 0:
                        ext_start = (d_ex['end'] + 1) if strand == '+' else (jxn['dPos'] + 1)
                        ext_end = (jxn['dPos'] - 1) if strand == '+' else (d_ex['start'] - 1)
                        d_net_shift = d_shift + _vcf_indel_seg_adj(pos_int, ref_seq, alt_seq, ext_start, ext_end)
                    b2_don_prefix = '' if jxn['sign'] > 0 else 'Loss of '
                    ev_desc = "{0}Exon {1} 5'ss shift ({2} bp, {3}; {4} {5})".format(
                        b2_don_prefix, d_ex['num'], _sai2_signed_int(d_net_shift),
                        short_phase(d_net_shift), jxn['short'], jxn['sTxt']
                    )
                    events.append((
                        jxn['delta'], 2,
                        'b2_don_{0}_{1}'.format(d_ex['num'], d_net_shift),
                        ev_desc
                    ))
            if a_idx != -1 and a_shift:
                a_ex = alt_a['exons'][a_idx]
                if (a_ex['c3'], a_ex['c5']) not in curr['exon_sigs']:
                    j_had_b_event = True
                    if jxn['delta'] > max_delta:
                        max_delta = jxn['delta']
                    affected_exon_sigs.add(('shift_acc', a_ex['c3'], a_ex['c5']))
                    a_net_shift = a_shift
                    if a_shift > 0 and jxn['sign'] > 0:
                        ext_start = (jxn['aPos'] + 1) if strand == '+' else (a_ex['end'] + 1)
                        ext_end = (a_ex['start'] - 1) if strand == '+' else (jxn['aPos'] - 1)
                        a_net_shift = a_shift + _vcf_indel_seg_adj(pos_int, ref_seq, alt_seq, ext_start, ext_end)
                    b2_acc_prefix = '' if jxn['sign'] > 0 else 'Loss of '
                    ev_desc = "{0}Exon {1} 3'ss shift ({2} bp, {3}; {4} {5})".format(
                        b2_acc_prefix, a_ex['num'], _sai2_signed_int(a_net_shift),
                        short_phase(a_net_shift), jxn['short'], jxn['sTxt']
                    )
                    events.append((
                        jxn['delta'], 2,
                        'b2_acc_{0}_{1}'.format(a_ex['num'], a_net_shift),
                        ev_desc
                    ))

            # Triggers (b3) and (b4): canonical adjacent junction on NM_alt
            if d_idx != -1 and d_shift == 0 and a_idx == d_idx + 1 and a_shift == 0:
                d_ex = alt_a['exons'][d_idx]
                a_ex = alt_a['exons'][a_idx]
                is_curr_canon_jxn = (jxn['dPos'], jxn['aPos']) in curr['canon_jxns']
                if not is_curr_canon_jxn:
                    j_had_b_event = True
                    if jxn['delta'] > max_delta:
                        max_delta = jxn['delta']
                    affected_exon_sigs.add(('canon_jxn', jxn['dPos'], jxn['aPos']))
                    if jxn['sign'] < 0:
                        ev_desc = 'Canonical loss Exon {0}->{1} ({2})'.format(
                            d_ex['num'], a_ex['num'], jxn['sTxt']
                        )
                    else:
                        ev_desc = 'Canonical junction Exon {0}->{1} ({2} {3})'.format(
                            d_ex['num'], a_ex['num'], jxn['short'], jxn['sTxt']
                        )
                    events.append((
                        jxn['delta'], 2,
                        'b3_{0}_{1}'.format(d_ex['num'], a_ex['num']),
                        ev_desc
                    ))

                # Trigger (b4): canonical adjacent junction touching a differing-size or terminal-vs-internal exon
                diff_flanks = []
                if (d_ex['c3'], d_ex['c5']) not in curr['exon_sigs']:
                    diff_flanks.append(d_ex)
                if (a_ex['c3'], a_ex['c5']) not in curr['exon_sigs']:
                    diff_flanks.append(a_ex)
                if diff_flanks:
                    j_had_b_event = True
                    if jxn['delta'] > max_delta:
                        max_delta = jxn['delta']
                    for diff_ex in diff_flanks:
                        affected_exon_sigs.add(('canon_diff_exon', diff_ex['c3'], diff_ex['c5']))
                    if is_curr_canon_jxn:
                        diff_nums = '/'.join(str(ex['num']) for ex in diff_flanks)
                        if jxn['sign'] < 0:
                            ev_desc = 'Canonical Exon {0}->{1} loss affecting alternative Exon {2} ({3} {4})'.format(
                                d_ex['num'], a_ex['num'], diff_nums, jxn['short'], jxn['sTxt']
                            )
                        else:
                            ev_desc = 'Canonical Exon {0}->{1} affecting alternative Exon {2} ({3} {4})'.format(
                                d_ex['num'], a_ex['num'], diff_nums, jxn['short'], jxn['sTxt']
                            )
                        events.append((
                            jxn['delta'], 2,
                            'b4_{0}_{1}'.format(d_ex['num'], a_ex['num']),
                            ev_desc
                        ))

            # Trigger (a) on 2D junction ends: unmatched canonical boundary on NM_curr matching NM_alt
            if jxn['dPos'] not in curr['donors'] and jxn['dPos'] in alt_a['donors']:
                alt_ex = alt_a['donors'][jxn['dPos']]
                matched_site_sigs.add(('don', jxn['dPos'], alt_ex['c3'], alt_ex['c5']))
                if jxn['delta'] > max_delta:
                    max_delta = jxn['delta']
                if not j_had_b_event:
                    ev_desc = "Matches canonical Exon {0} 5'ss ({1} {2})".format(
                        alt_ex['num'], jxn['short'], jxn['sTxt']
                    )
                    events.append((jxn['delta'], 1, 'a_don_{0}'.format(alt_ex['num']), ev_desc))
            if jxn['aPos'] not in curr['acceptors'] and jxn['aPos'] in alt_a['acceptors']:
                alt_ex = alt_a['acceptors'][jxn['aPos']]
                matched_site_sigs.add(('acc', jxn['aPos'], alt_ex['c3'], alt_ex['c5']))
                if jxn['delta'] > max_delta:
                    max_delta = jxn['delta']
                if not j_had_b_event:
                    ev_desc = "Matches canonical Exon {0} 3'ss ({1} {2})".format(
                        alt_ex['num'], jxn['short'], jxn['sTxt']
                    )
                    events.append((jxn['delta'], 1, 'a_acc_{0}'.format(alt_ex['num']), ev_desc))

        # Trigger (a) on strong 1D site changes (DL / AL / DG / AG)
        for site in strong_1d_sites:
            if site['type'] == 'don' and \
                    site['gPos'] not in curr['donors'] and \
                    site['gPos'] in alt_a['donors']:
                alt_ex = alt_a['donors'][site['gPos']]
                matched_site_sigs.add(('don', site['gPos'], alt_ex['c3'], alt_ex['c5']))
                if site['delta'] > max_delta:
                    max_delta = site['delta']
                ev_desc = "Matches canonical Exon {0} 5'ss ({1} {2})".format(
                    alt_ex['num'], site['short'], site['sTxt']
                )
                events.append((site['delta'], 1, 'a1d_don_{0}'.format(alt_ex['num']), ev_desc))
            elif site['type'] == 'acc' and \
                    site['gPos'] not in curr['acceptors'] and \
                    site['gPos'] in alt_a['acceptors']:
                alt_ex = alt_a['acceptors'][site['gPos']]
                matched_site_sigs.add(('acc', site['gPos'], alt_ex['c3'], alt_ex['c5']))
                if site['delta'] > max_delta:
                    max_delta = site['delta']
                ev_desc = "Matches canonical Exon {0} 3'ss ({1} {2})".format(
                    alt_ex['num'], site['short'], site['sTxt']
                )
                events.append((site['delta'], 1, 'a1d_acc_{0}'.format(alt_ex['num']), ev_desc))

        if not matched_site_sigs and not affected_exon_sigs:
            continue

        # Local genomic geometry signature for deduplicating identical-impact isoforms
        geom_sig = (
            tuple(sorted(matched_site_sigs, key=sig_sort_key)),
            tuple(sorted(affected_exon_sigs, key=sig_sort_key))
        )

        # Build concise factual summary from top 2 highest-delta distinct events
        events.sort(key=lambda ev: (-ev[0], -ev[1], ev[3]))
        summary_parts = []
        seen_ev_keys = set()
        seen_ev_descs = set()
        for _, _, ev_key, ev_desc in events:
            if ev_key in seen_ev_keys or ev_desc in seen_ev_descs:
                continue
            seen_ev_keys.add(ev_key)
            seen_ev_descs.add(ev_desc)
            summary_parts.append(ev_desc)
            if len(summary_parts) >= 2:
                break
        summary_text = '; '.join(summary_parts)

        # Guard transcript_road_signs against None, error dicts, or missing keys
        rs_entry = None
        if isinstance(transcript_road_signs, dict) and 'error' not in transcript_road_signs:
            rs_entry = transcript_road_signs.get(alt_refseq)
        if not isinstance(rs_entry, dict):
            rs_entry = {}
        is_mane = bool(rs_entry.get('mane_select'))
        is_mane_plus = bool(rs_entry.get('mane_plus_clinical'))
        is_refseq_sel = bool(rs_entry.get('refseq_select'))

        other_match = same_gene_other_map.get(alt_refseq)
        in_db = bool(other_match)
        is_md_canon = (alt_refseq in canon_set) or bool(
            other_match and 'canonical' in other_match and other_match['canonical']
        )
        _, parsed_ver = decompose_transcript(alt_refseq)
        nm_ver = parsed_ver if parsed_ver is not None else 0

        priority = (
            0 if is_mane else 1,
            0 if is_mane_plus else 1,
            0 if is_md_canon else 1,
            0 if is_refseq_sel else 1,
            -nm_ver,
            0 if in_db else 1,
            -round(max_delta, 4),
            alt_refseq
        )
        item = {
            'refseq': alt_refseq,
            'inDb': in_db,
            'featureId': other_match['feature_id'] if other_match else None,
            'cName': other_match['c_name'] if other_match else None,
            'isCanonical': bool(is_md_canon),
            'maneSelect': is_mane,
            'manePlusClinical': is_mane_plus,
            'refseqSelect': is_refseq_sel,
            'maxDelta': '{0:.2f}'.format(max_delta),
            'color': get_splice_predictor_color('spliceai2', max_delta),
            'summary': summary_text
        }
        prev = best_by_geom.get(geom_sig)
        if prev is None or priority < prev[0]:
            best_by_geom[geom_sig] = (priority, item)

    ranked = sorted(best_by_geom.values(), key=lambda pair: pair[0])
    return [pair[1] for pair in ranked[:max_transcripts]]


def get_genomic_values(genome, vv_data, vv_key_var):
    if genome in vv_data[vv_key_var]['primary_assembly_loci']:
        g_name_obj = re.search(
            r':g\.(.+)$',
            vv_data[vv_key_var]['primary_assembly_loci'][genome]['hgvs_genomic_description']
        )
        chr_obj = re.search(
            r'chr([\dXYM]{1,2})$',
            vv_data[vv_key_var]['primary_assembly_loci'][genome]['vcf']['chr']
        )
        if len(
            vv_data[vv_key_var]['primary_assembly_loci'][genome]['vcf']['ref']
        ) > 49 or \
            len(
            vv_data[vv_key_var]['primary_assembly_loci'][genome]['vcf']['alt']
        ) > 49:
            # flash('MobiDetails currently only accepts variants of length
            #  < 50 bp (SNVs ans small insertions/deletions', 'w3-pale-red')
            # flash is only useful if we return a new page
            # which is not the case here
            return {
                'mobidetails_error':
                """
                MobiDetails currently only accepts variants of length < 50 bp (SNVs ans small insertions/deletions)
                """
            }
        if chr_obj and \
                g_name_obj:
            return {
                'genome_version': genome,
                'g_name': g_name_obj.group(1),
                'chr': chr_obj.group(1),
                'pos': vv_data[vv_key_var]['primary_assembly_loci'][genome]['vcf']['pos'],
                'pos_ref': vv_data[vv_key_var]['primary_assembly_loci'][genome]['vcf']['ref'],
                'pos_alt': vv_data[vv_key_var]['primary_assembly_loci'][genome]['vcf']['alt']
            }
        return None
    return None


def check_vv_variant_data(vv_key_var, vv_data):
    # checks whether a variant VV json contains all the required fields
    # but if VV automapped, vv_key_var won't be found anymore
    # need to get at least the right transcript
    if vv_key_var not in vv_data:
        variant_regexp = regexp['variant']
        ncbi_transcript_regexp = regexp['ncbi_transcript']
        nm_match = re.search(rf'({ncbi_transcript_regexp}):[cn]\.{variant_regexp}', vv_key_var)
        if nm_match:
            current_nm = nm_match.group(1)
            for vv_key in vv_data:
                vv_nm_match = re.search(rf'{current_nm}:[cn]\.{variant_regexp}', vv_key)
                if vv_nm_match:
                    vv_key_var = vv_key
    if vv_key_var in vv_data:
        if 'primary_assembly_loci' not in vv_data[vv_key_var] or \
                'hg38' not in vv_data[vv_key_var]['primary_assembly_loci']:
            return 'The variant does not seem to map properly on hg38, which is mandatory for MD to treat it.'
        if 'hgvs_genomic_description' not in vv_data[vv_key_var]['primary_assembly_loci']['hg38']:
            return 'The variant is lacking proper genomic description in the variant validation.'
        if 'vcf' not in vv_data[vv_key_var]['primary_assembly_loci']['hg38']:
            return 'The variant is lacking VCF description in the variant validation.'
        if 'chr' not in vv_data[vv_key_var]['primary_assembly_loci']['hg38']['vcf']:
            return 'The variant is lacking chr description in the variant validation.'
        if 'pos' not in vv_data[vv_key_var]['primary_assembly_loci']['hg38']['vcf']:
            return 'The variant is lacking position description in the variant validation.'
        if 'ref' not in vv_data[vv_key_var]['primary_assembly_loci']['hg38']['vcf']:
            return 'The variant is lacking reference description in the variant validation.'
        if 'alt' not in vv_data[vv_key_var]['primary_assembly_loci']['hg38']['vcf']:
            return 'The variant is lacking alternative description in the variant validation.'
        # deprecated david 20251107 refgene is no longer mandatory
        # if 'hgvs_refseqgene_variant' not in vv_data[vv_key_var]:
        #     return 'The variant is lacking RefSeqGene description in the variant validation.'
        # genic variants only
        if vv_key_var != 'intergenic_variant_1':
            if 'hgvs_predicted_protein_consequence' not in vv_data[vv_key_var]:
                return 'The variant is lacking protein description in the variant validation.'
            if 'tlr' not in vv_data[vv_key_var]['hgvs_predicted_protein_consequence']:
                return 'The variant is lacking protein description in the variant validation.'
            if 'variant_exonic_positions' not in vv_data[vv_key_var]:
                return 'The variant is lacking exonic description in the variant validation.'
            else:
                ncbi_chrom_regexp = regexp['ncbi_chrom']
                variant_regexp = regexp['variant']
                match_obj = re.search(
                    rf'^({ncbi_chrom_regexp}):g\.{variant_regexp}$',
                    vv_data[vv_key_var]['primary_assembly_loci']['hg38']['hgvs_genomic_description']
                )
                if match_obj:
                    ncbi_chr = match_obj.group(1)
                    if ncbi_chr not in vv_data[vv_key_var]['variant_exonic_positions']:
                        return 'The variant is lacking chromosomic description in the variant validation.'
                    if 'start_exon' not in vv_data[vv_key_var]['variant_exonic_positions'][ncbi_chr] or \
                            'end_exon' not in vv_data[vv_key_var]['variant_exonic_positions'][ncbi_chr]:
                        return 'The variant is lacking exonic description in the variant validation.'
        return True
    # print(vv_data)
    return False


def return_vv_validation_warnings(vv_data):
    # when check_vv_variant_data is False, check if errors need to be returned
    # we need to deal with most errors here, e.g.:
    # - Variant reference (G) does not agree with reference sequence (C)
    # - Using a transcript reference sequence to specify a variant position that
    # lies outside of the reference sequence is not HGVS-compliant
    # - base start position must be <= end position
    # - lacking characters
    # recent VV also return:
    #  "LovdSyntaxcheckWarning: An insertion must be provided with the two positions between which the insertion has taken place.",
    #  "LovdSyntaxcheckError: The inserted sequence must be provided for insertions.",
    #  "LovdSyntaxcheckSuggestions: [NM_001943.5:c.705_706ins, 0.07]",
    #  "LovdSyntaxcheckSuggestions: [NM_001943.5:c.706_707ins, 0.03]",
    # interesting to return warning, error and suggestion with p > 0.5
    for key in vv_data:
        if key == 'validation_warning_1':
            for field in vv_data[key]:
                if field == 'validation_warnings':
                    vv_lovd_error = ''
                    for warning in vv_data[key][field]:
                        # LOVD syntax check treatment
                        lovd_syntax_obj = re.search(r'^LovdSyntaxcheck[EW]\w+:\s(.+)$', warning)
                        if lovd_syntax_obj:
                            if lovd_syntax_obj.group(1) == "To verify intronic positions, add a genomic context to the transcript reference sequence.":
                                continue
                            vv_lovd_error = '{0}<br />- {1}'.format(vv_lovd_error, lovd_syntax_obj.group(1))
                            continue
                        variant_regexp = regexp['variant']
                        ncbi_transcript_regexp = regexp['ncbi_transcript']
                        lovd_sugg_obj = re.search(rf'LovdSyntaxcheckSuggestions:\s\[({ncbi_transcript_regexp}:[cn].{variant_regexp}),\s([\d\.]+)\]$', warning)
                        if lovd_sugg_obj:
                            if float(lovd_sugg_obj.group(2)) >= 0.5:
                                vv_lovd_error = '{0}<br />- Did you mean {1}? (Suggestion provided by LOVDSyntaxChecker)'.format(vv_lovd_error, lovd_sugg_obj.group(1))
                            continue
                        if vv_lovd_error != '':
                            return vv_lovd_error
                        if re.search('does not agree with reference sequence', warning):
                            return '<br />- {0}'.format(warning)
                        if re.search('base start position must be <= end position:', warning):
                            return '<br />- {0}'.format(warning)
                        if re.search('Removing redundant reference bases from variant description', warning):
                            return '<br />- {0}'.format(warning)
                        if re.search('does not correspond with an exon boundary for transcript', warning):
                            return '<br />- {0}'.format(warning)
                        # if re.search('expected one of', warning):
                        #     return warning
                        # if re.search('end of input', warning):
                        #     return warning
                        # if re.search('is not formatted following the HGVS guidelines', warning):
                        #     return warning
                        if re.search('Variant coordinate is out of the bound of CDS region', warning):
                            return '<br />- {0}'.format(warning)
                        # if re.search('insertion length must be', warning):
                        #     return warning
                        if re.search('start or end or both are beyond the bounds of transcript record', warning):
                            return '<br />- {0}'.format(warning)
                        # if re.search('base start position must be <= end position', warning):
                        #     return warning
                        if re.search('The given coordinate is outside the bounds of the reference sequence.', warning):
                            return '<br />- {0}'.format(warning)
                        # if re.search('Interval end position', warning):
                        #     return warning
                        # if re.search('An insertion must be provided with the two positions between which the insertion has taken place', warning):
                        #     return warning
                        # if re.search('Variant start position and/or end position are beyond the CDS end position and likely also beyond the end of the selected reference sequence', warning):
                        #     return warning
                        # if re.search('The inserted sequence must be provided for insertions or deletion-insertions', warning):
                        #     return warning
                        # if re.search('Length implied by coordinates must equal sequence deletion length', warning):
                        #     return warning
                        match_obj = re.search('(Using a transcript reference sequence to specify a variant position that lies outside of the reference sequence is not HGVS-compliant)[:\.].*', warning)
                        if match_obj:
                            return match_obj.group(1)
    return ''


def prepare_email_html(title, message, send_url=True):
    if send_url is False:
        return render_template(
            'md/email.html',
            title=title,
            message=message,
            url=''
        )
    return render_template(
        'md/email.html',
        title=title,
        message=message,
        url=request.base_url
    )


def send_email(message, mail_object, receiver, bcc_receiver=None):
    if "MAIL_USERNAME" in app.config:
        msg = Message(
            mail_object,
            sender=app.config["MAIL_USERNAME"],
            recipients=receiver,
            bcc=bcc_receiver
        )
        msg.html = message
        mail.send(msg)


def send_error_email(message, mail_object):
    if "MAIL_USERNAME" in app.config:
        msg = Message(
            mail_object,
            # sender=params['mail_username'],
            sender=app.config["MAIL_USERNAME"],
            # recipients=[params['mail_error_recipient']]
            recipients=[app.config["MAIL_ERROR_RECIPIENT"]]
        )
        msg.html = message
        mail.send(msg)


def maxentscan(w, y, seq, scantype, a=0, x=26):
    # takes a sequence and positions as input
    # returns a list of sequences
    # a = window slider
    # x = pos 1st nt / mutation (26)
    # y = len(var)
    # z = len(resulting seq) must be = 9|23
    # w = len(seq required) = 9|23
    z = w
    seq = seq.replace(' ', '').replace('-', '')
    pos1 = pos2 = 0
    seqs = []
    seqs_html = []
    while z == w and \
            pos2 < len(seq):
        pos1 = x - w + a
        pos2 = pos1 + w - 1
        z = (pos2 - pos1 + 1)
        # get substring
        interest_seq = '{}\n'.format(seq[pos1-1:pos2])
        seqs.append(interest_seq)
        # we need to html highlight the mutant sequence so to retrieve it here
        # r is the beginning of the subseq and defined as
        # ((len(seq required 4 maxent; 9 or 23) - window position - 1) -
        # (len(var) -2)))
        # s is the end of the substring being r + len(var)
        # limitation for delins => the size is the size of the deleted sequence
        r = (w - a - 1) - (y - 2)
        s = r + y
        # we need to remap r and s if < 0
        if (r < 0):
            r = 0
            s = s + abs(r)
            if s < 0:
                s = 0
        # print('r: {0};s: {1}'.format(r, s))
        seqs_html.append(
            '{0}<span class="w3-text-red"><strong>{1}</strong></span>{2}'
            .format(interest_seq[:r], interest_seq[r:s], interest_seq[s:])
        )
        a += 1
    # create temp file and launch maxentscan
    tf = tempfile.NamedTemporaryFile()
    # print(tf.name)
    tf.write(bytes(''.join(seqs), encoding='utf-8'))
    tf.seek(0)
    # cannot figure out why the above line is mandatory
    # but without it the file is empty
    # print(tf.read())
    result = subprocess.run(
        [
            ext_exe['perl'],
            '{}'.format(
                ext_exe[
                    'maxentscan{}'.format(scantype)
                ]
            ),
            '{}'.format(tf.name)
        ],
        stdout=subprocess.PIPE
    )
    if result.returncode == 0:
        return [str(result.stdout, 'utf-8'), seqs_html]
    return ['There has been an error while processing MaxEntScan', '']


def select_mes_scores(scoreswt, html_wt, scoresmt, html_mt, cutoff, threshold):
    # get 2 lists of wt and mt scores, returns only those
    # which have a 15% variation
    signif_scores = {}
    for i in range(len(scoreswt)):
        # a score is
        # CAAATTCTG\t-17.88
        if i < len(scoresmt):
            wt = scoreswt[i].split()
            mt = scoresmt[i].split()
            if len(wt) == 2 and \
                    len(mt) == 2 and \
                    wt[1] != '' and \
                    mt[1] != '':
                if float(wt[1]) != 0:
                    variation = (
                        float(mt[1]) - float(wt[1])
                    ) / abs(float(wt[1]))
                else:
                    variation = float(wt[1])
                if abs(variation) >= float(cutoff) and \
                        (float(mt[1]) > threshold or
                            float(wt[1]) > threshold):
                    # get span with exon/intron depending on score5 or score 3
                    html_seqwt = html_seqmt = ''
                    if len(wt[0]) == 9:
                        # score 5
                        html_seqwt = '<strong>{0}</strong>{1}'.format(
                            wt[0][:3], wt[0][3:].lower()
                        )
                        html_seqmt = '<strong>{0}</strong>{1}'.format(
                            mt[0][:3], mt[0][3:].lower()
                        )
                    else:
                        html_seqwt = '{0}<strong>{1}</strong>'.format(
                            wt[0][:20].lower(), wt[0][20:]
                        )
                        html_seqmt = '{0}<strong>{1}</strong>'.format(
                            mt[0][:20].lower(), mt[0][20:]
                        )
                    signif_scores[i] = [
                        wt[0], wt[1], mt[0], mt[1], round(variation*100, 2),
                        html_wt[i], html_seqwt, html_mt[i], html_seqmt
                    ]
    return signif_scores


def get_maxent_natural_sites_scores(chrom, strand, scantype, positions):
    # 1st we need the sequences and therefore determine
    # start and end of interest
    segment_start = int(positions['segment_start'])
    segment_end = int(positions['segment_end'])
    x = y = None
    if scantype == 3:
        if strand == '+':
            x = segment_start-21
            y = segment_start+2
        else:
            x = segment_start-3
            y = segment_start+20

    else:
        if strand == '+':
            x = segment_end-3
            y = segment_end+6
        else:
            x = segment_end-7
            y = segment_end+2

    genome = twobitreader.TwoBitFile('{}.2bit'.format(
        local_files['human_genome_hg38']['abs_path'])
    )
    current_chrom = genome['chr{}'.format(chrom)]
    seq_slice = current_chrom[x:y].upper()
    if strand == '-':
        seq_slice = reverse_complement(seq_slice).upper()
    # create temp file and launch maxentscan
    tf = tempfile.NamedTemporaryFile()
    # print(tf.name)
    tf.write(bytes(seq_slice, encoding='utf-8'))
    tf.seek(0)
    if scantype == 3:
        formatted_seq = '{0}{1}'.format(seq_slice[:20].lower(), seq_slice[20:])
    else:
        formatted_seq = '{0}{1}'.format(seq_slice[:3], seq_slice[3:].lower())
    # cannot figure out why the above line is mandatory but
    # without it the file is empty
    # print(tf.read())
    result = subprocess.run(
        [
            '/usr/bin/perl',
            '{}'.format(ext_exe['maxentscan{}'.format(scantype)]),
            '{}'.format(tf.name)
        ],
        stdout=subprocess.PIPE
    )
    if result.returncode == 0:
        return [
            float(
                re.split(
                    '\n',
                    re.split(
                        '\t', str(result.stdout, 'utf-8')
                    )[1]
                )[0]
            ),
            formatted_seq
        ]
    return ['There has been an error while processing MaxEntScan', '']


def lovd_error_html(text):
    return """
    <tr>
        <td class="w3-left-align" id="lovd_feature" style="vertical-align:middle;">LOVD Matches:</td>
        <td class="w3-left-align" style="vertical-align:middle;">{}</td>
        <td class="w3-left-align" id="lovd_description" style="vertical-align:middle;">
            <em class="w3-small">LOVD match in public instances</em>
        </td>
    </tr>
    """.format(text)


def format_mirs(record):
    mir_html = ''
    mir_list = []  # to remove multiple occurences
    for mir in re.split(';', record):
        if mir != '.':
            mir_small = mir
            if mir not in mir_list:
                mir_list.append(mir)
                match_obj = re.search('^hsa-(.+)$', mir)
                if match_obj:
                    mir_small = match_obj.group(1)
                mir_html = "{0}<a href='{1}{2}' target='_blank' title='Link to miRBase'>{3}</a><br />".format(
                    mir_html, urls['mirbase'], mir, mir_small
                )
        else:
            mir_html = mir
    return mir_html


def check_api_key(db, api_key=None):  # in api
    # print('API key: {}'.format(api_key))
    curs = db.cursor(cursor_factory=psycopg2.extras.DictCursor)
    if api_key:        
        if len(api_key) != 43:
            print(api_key)
            return {'mobidetails_error': 'Invalid API key'}
        else:
            api_match = re.search('^([\w-]+)$', api_key)
            if api_match:
                key_regexp_checked = api_match.group(1)
                curs.execute(
                    """
                    SELECT *
                    FROM mobiuser
                    WHERE api_key = %s
                        AND activated = 't'
                    """,
                    (key_regexp_checked,)
                )
                res = curs.fetchone()
                if res is None:
                    return {'mobidetails_error': 'Unknown API key or unactivated account'}
                else:
                    return {'mobiuser': res}
            else:
                return {'mobidetails_error': 'Bad chars in API key'}
    elif request.referrer is not None and \
            (parse_url(request.referrer).hostname == host['dev'] or
                parse_url(request.referrer).hostname == host['prod']):        
        return {'mobiuser': get_api_key(curs, None, 'user_object')}
    return {'mobidetails_error': 'No API key provided'}


def check_caller(caller):  # in api
    if caller != 'browser' and \
            caller != 'cli':
        return 'Invalid caller submitted'
    return 'Valid caller'


def get_api_key(curs, api_key=None, mode='key_only'):
    # when we need an API key just to trigger an API action e.g. in upload.py => mode key_only
    # mode user_object called from API to hide default API key when redirecting
    if g.user:
        return g.user['api_key']
    else:
        curs.execute(
            """
            SELECT *
            FROM mobiuser
            WHERE username = 'mobidetails'
            """
        )
        res = curs.fetchone()
        if res:
            api_key = res['api_key'] if mode == 'key_only' else res
            return api_key


def get_api_key_from_request(request):
    """
    get the API key from a POST query

    Args:
        request (urllib3.request.Request): Request object with headers

    Returns:
        str: API key or None
    """
    # get Authorization from POST header, see https://github.com/vidboda/MobiDetails/issues/118
    if request.headers.get('Authorization'):
        return get_bearer_token(request)
    else:
        # get it from POST param
        return get_post_param(request, 'api_key')
    return None


def get_bearer_token(request):
    """
    get the bearer token

    Args:
        request (urllib3.request.Request): Request object with headers

    Returns:
        str: Bearer token or None
    """
    # Get the Authorization header from the request
    authorization_header = request.headers.get('Authorization')
    # Check if the header exists AND starts with 'Bearer '
    if authorization_header and authorization_header.startswith('Bearer '):
        # Returns the token afetr "Bearer "
        return authorization_header.split('Bearer ')[1].strip()
    return None


def get_post_param(request, param):
    # swagger/curl sends request.args e.g.
    # curl -X POST "http://10.34.20.79:5001/api/variant/create?variant_chgvs=
    # NM_005422.2%3Ac.5040G%3ET&api_key=XXX" -H  "accept: application/json"
    # while
    # urllib3 request from create_vars_batch.py sends request.form
    if param:
        if request.args.get(param):
            return request.args.get(param)
        elif param in request.form:
            return request.form[param]
    return None


def get_genebe_acmg_criterion_color(criterion, criterion_modulation):
    # criterion = str(criterion)
    if re.match('^P', criterion):
        # pathogenic
        if criterion_modulation == 'Very_Strong':
            return 'w3-pink'
        elif criterion_modulation == 'Strong':
            return 'w3-red'
        elif criterion_modulation == 'Moderate':
            return 'w3-deep-orange'
        elif criterion_modulation == 'Supporting':
            return 'w3-orange'
    else:
        # benign
        if criterion_modulation == 'Very_Strong' or criterion == 'BA1':
            return 'w3-teal'
        elif criterion_modulation == 'Strong':
            return 'w3-green'
        elif criterion_modulation == 'Moderate':
            return 'w3-light-green'
        elif criterion_modulation == 'Supporting':
            return 'w3-lime'
    return None


def get_acmg_criterion_color(criterion):
    criterion = str(criterion)
    if re.search(r'^PS', criterion) or \
            re.search(r'^PVS', criterion):
        return 'w3-red'
    elif re.search(r'^PM', criterion):
        return 'w3-deep-orange'
    elif re.search(r'^PP', criterion):
        return 'w3-orange'
    elif re.search(r'^BP', criterion):
        return 'w3-teal'
    elif re.search(r'^B[SA]', criterion):
        return 'w3-green'
    return None


def run_spip(gene_symbol, nm_acc, c_name, variant_id):
    # send job to dedicated server
    spip_input = "{0}\t{1}:{2}.{3}".format(
        gene_symbol,
        nm_acc,
        get_var_beginning(nm_acc),
        c_name
    )
    try:
        req_results = requests.post(
            '{0}/spip'.format(urls['spliceai_internal_server']),
            json={'spip_input': spip_input},
            headers={'Content-Type': 'application/json'},
            timeout=(10, 60) # connect, read
        )
    except requests.exceptions.ConnectionError:
        return '<p style="color:red">Failed to establish a connection to the SPiP server.</p>'
    except requests.exceptions.ReadTimeout:
        return '<p style="color:red">Spip server took too long to respond.</p>'
    except requests.exceptions.Timeout:
        return '<p style="color:red">Spip server timed out.</p>'
    except Exception:
        return """
        <span class="w3-padding">Unable to run SPiP API - Error returned</span>
        """
    if req_results.status_code == 200:
        spip_results = json.loads(req_results.content)
        if spip_results['spip_return_code'] == 0 and \
                spip_results['error'] is None:
            # cache
            with open('{0}{1}.txt'.format(local_files['spip']['abs_path'], variant_id), "w") as spip_out:
                spip_out.write(spip_results['result'])
            return spip_results['result']
        elif spip_results['error']:
            return spip_results['error']
    return 'There has been an error while processing SPiP'
    # LOCAL execution of SPiP
    # tf = tempfile.NamedTemporaryFile(suffix='.txt')
    # # temp file replaced w/ real file to perform caching
    # tf.write(
    #     bytes('gene\tvarID\n{0}\t{1}:c.{2}'.format(
    #         gene_symbol, nm_acc, c_name
    #     ), encoding='utf-8')
    # )
    # tf.seek(0)
    # # SPiP v1:
    # # '-f',
    # # '{}.fa'.format(local_files['human_genome_hg38']['abs_path']),
    # # '-s',
    # # '{}'.format(ext_exe['samtools']),
    # result = subprocess.run(
    #     [
    #         ext_exe['Rscript'],
    #         '{}'.format(ext_exe['spip']),
    #         '-I',
    #         '{}'.format(tf.name),
    #         '-O',
    #         '{0}{1}.txt'.format(local_files['spip']['abs_path'], variant_id),
    #         '-g',
    #         'hg38'
    #     ],
    #     stdout=subprocess.DEVNULL,
    #     stderr=subprocess.STDOUT
    # )
    # if result.returncode == 0:
    #     # print('SPiP: {}'.format(result_file))
    #     with open('{0}{1}.txt'.format(local_files['spip']['abs_path'], variant_id), "r") as spip_out:
    #         result_file = spip_out.read()
    #     return result_file
    # return 'There has been an error while processing SPiP'


def format_spip_result(result_spip, caller):
    spip_list = re.split('\n', result_spip)
    try:
        headers_spip = re.split('\t', spip_list[0])
        scores_spip = re.split('\t', spip_list[1])
    except IndexError:
        return 'There has been an error while processing SPiP {0}'.format(spip_list)
    i = 0
    dict_spip = {}
    for header in headers_spip:
        if re.search(
            r'(gene|varID|chr|strand|gNomen|varType|ntChange|ExonInfo|transcript|seqPhysio|seqMutated)',
            header
                ):
            i += 1
            continue
        if header == 'Interpretation':
            if re.search(r'\+', scores_spip[i]):
                # we split intepretations with ' + ', then translate it
                # and rejoin with the same separator
                splitted_int = re.split(r' \+ ', scores_spip[i])
                formatted_list = ''
                for interpretation in splitted_int:
                    formatted_list += ' + {}'.format(
                        spip_annotations[interpretation]
                    )
                if caller == 'browser':
                    dict_spip[header] = [
                        formatted_list,
                        spip_headers[header]
                    ]
                else:
                    dict_spip[header] = formatted_list
                i += 1
                continue
            if caller == 'browser':
                dict_spip[header] = [
                    spip_annotations[scores_spip[i]],
                    spip_headers[header]
                ]
            else:
                dict_spip[header] = spip_annotations[scores_spip[i]]
            i += 1
            continue
        if caller == 'browser':
            if header == 'InterConfident':
                header = 'Risk'
            if header == 'mutInPBarea':
                header = 'mutInBParea'
            if scores_spip[i] == 'No available':
                scores_spip[i] = 'Not available'
            if scores_spip[i] == 'Outside SPiCE Interpretation':
                scores_spip[i] = 'Out of SPiCE interpretation region'
            dict_spip[header] = [
                scores_spip[i],
                spip_headers[header]
            ]
        else:
            dict_spip[header] = scores_spip[i]
        i += 1
    return dict_spip


def get_running_mode():
    return app.config['RUN_MODE']


def get_tinyurl_api_key():
    return app.config['TINY_URL_API_KEY']


def get_vv_token():
    return app.config['VV_TOKEN']


def get_frog_token():
    return app.config['FROG_API_KEY']


def build_redirect_url(incoming_url=None):
    # method to rebuild URL and avoid Untrusted URL redirection
    # if re.search(r'https?:\/\/', incoming_url):
    parse_results = parse_url(incoming_url)
    if not parse_results:
        return None
    elif parse_results.scheme != '':
        return '{0}://{1}{2}{3}#{4}'.format(
            parse_results.scheme,
            parse_results.netloc,
            parse_results.path,
            parse_results.query,
            parse_results.fragment
        )
    elif re.search(r'^\/', incoming_url):
        if parse_results.fragment:
            return '{0}{1}#{2}'.format(
                parse_results.path,
                parse_results.query,
                parse_results.fragment
            )
        else:
            return '{0}{1}'.format(
                parse_results.path,
                parse_results.query,
            )
    # if incoming_url is None:
    #     return None
    # elif url_parse(incoming_url).scheme:
    #     return '{0}://{1}{2}{3}#{4}'.format(
    #         url_parse(incoming_url).scheme,
    #         url_parse(incoming_url).netloc,
    #         url_parse(incoming_url).path,
    #         url_parse(incoming_url).query,
    #         url_parse(incoming_url).fragment
    #     )
    # elif re.search(r'^\/', incoming_url):
    #     if url_parse(incoming_url).fragment:
    #         return '{0}{1}#{2}'.format(
    #             url_parse(incoming_url).path,
    #             url_parse(incoming_url).query,
    #             url_parse(incoming_url).fragment
    #         )
    #     else:
    #         return '{0}{1}'.format(
    #             url_parse(incoming_url).path,
    #             url_parse(incoming_url).query,
    #         )
        # return incoming_url
    return None


def get_clingen_criteria_specification_id(current_gene_symbol):
    # clingen_index = open(local_files['clingen_criteria_specification_index']['abs_path'], 'r')
    # if the list becomes too long, store id directly in DB
    with open(local_files['clingen_criteria_specification_index']['abs_path'], 'r') as clingen_index:
        for gene_symbol in clingen_index:
            if re.search(f'^{current_gene_symbol}$', gene_symbol):
                # get clingen spec page id in json
                with open(local_files['clingen_criteria_specification']['abs_path'], 'r', encoding='utf-8') as clingen_file:
                    clingen_json = json.load(clingen_file)
                if 'data' in clingen_json:
                    for rule in clingen_json['data']:
                        if 'genes' in rule:
                            for gene in rule['genes']:
                                if 'label' in gene and \
                                        gene['label'] == current_gene_symbol:
                                    # we're in
                                    return rule['svi']['id']
    return None


def spliceai_internal_api_hello():
    try:
        hello = json.loads(
            http.request(
                'GET',
                '{0}/hello'.format(urls['spliceai_internal_server']),
                headers=api_agent,
                timeout=urllib3.Timeout(connect=10, read=60)
            ).data.decode('utf-8')
        )
        if hello['spliceai_mtp_status'] == "running":
            return True
        else:
            raise Exception
    except Exception:
        return False


def create_tabix_index(bgz_file, type='bed', comment_char='t'):
    # run tabix on bgzipped file - here bedgraph.gz from spliceai_visual
    # launched by subprocess
    # there is a python tabix and puretabix modules, but only to read
    result = subprocess.run(
            [
                ext_exe['tabix'],
                '-p{0}'.format(type),
                '-c{0}'.format(comment_char),
                '-f',
                bgz_file
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT
        )
    if result.returncode == 0:
        return 'ok'
    send_error_email(
        prepare_email_html(
            'MobiDetails error',
            """
            <pThe tabix indexing of file {0} failed with subprocess code: {1}<br/>OutErr: {2}</p>
            """.format(
                bgz_file, result.returncode, result.stdout
            )
        ),
        '[MobiDetails - Tabix Error]'
    )
    return 'notok'


def bgzip_data_onto_file(data, file):
    try:
        with open(
                file,
                'wb'
            ) as target_file:
            with bgzip.BGZipWriter(target_file) as bgzip_fh:
                bgzip_fh.write(bytes(data, encoding='ascii'))
    except Exception as e:
        send_error_email(
            prepare_email_html(
                'MobiDetails error',
                """
                <pThe bgzip compression of file {0} failed with args: {1}</p>
                """.format(
                    file, e.args
                )
            ),
            '[MobiDetails - Tabix Error]'
        )
        return 'notok'
    return 'ok'


# left behind for the moment - the idea was to generate bgzipped inedx pre-computed transcripts bedgraphs live, but original file for genes on strand minus are not sorted
# this would need a sort step somewhere
# maybe it would be more efficient to sort once for all all txt.gz files, then remove all baedgraphs from the transcript folder, and switch to this function
def build_compress_bedgraph_from_raw_spliceai(chrom, header, input_file_basename, output_file_basename=False):
    nochr_chrom_regexp = regexp['nochr_chrom']
    # build new bedgraph from .txt.gz
    chr_addition = ''
    if output_file_basename is False:
        output_file_basename = input_file_basename
    else:
        chr_addition = 'chr'
    try:
        # transform data from the txt.gz format to bedgraph
        with gzip.open(
            '{0}.txt.gz'.format(input_file_basename),
            'rt'
        ) as spliceai_raw_file:
            bedgraph_data = header
            for line in spliceai_raw_file:
                if re.search(rf'^{chr_addition}{nochr_chrom_regexp}', line):
                    line_list = re.split('\t', line)
                    spliceai_max_score = line_list[3] if float(line_list[3]) > float(line_list[4]) else - float(line_list[4])
                    bedgraph_data = bedgraph_data + '{0}\t{1}\t{2}\t{3}\n'.format(chrom, int(line_list[1]) - 1, line_list[1], spliceai_max_score)
    except Exception as e:
        send_error_email(
            prepare_email_html(
                'MobiDetails error',
                """
                <pThe bgzip compression of file {0} failed with args: {1}</p>
                """.format(
                    input_file_basename, e.args
                )
            ),
            '[MobiDetails - Tabix Error]'
        )
        return 'notok'
    # actual compression
    bgzip_data_onto_file(bedgraph_data, '{0}.bedGraph.gz'.format(output_file_basename))
    # run tabix
    result = create_tabix_index('{0}.bedGraph.gz'.format(output_file_basename))
    if result == 'ok':
        return 'ok'
    return 'notok'


# deprecated 20230704 we need compressed bedgraphs
def build_bedgraph_from_raw_spliceai(chrom, header1, header2, input_file_basename, output_file_basename=False):
    nochr_chrom_regexp = regexp['nochr_chrom']
    # build new bedgraph from .txt.gz
    chr_addition = ''
    if output_file_basename is False:
        output_file_basename = input_file_basename
    else:
        chr_addition = 'chr'
    with gzip.open(
        '{0}.txt.gz'.format(input_file_basename),
        'rt'
    ) as spliceai_raw_file:
            with open(
            '{0}.bedGraph'.format(output_file_basename),
            'w'
            ) as bedgraph_file:
                bedgraph_file.writelines([header1, header2])
                for line in spliceai_raw_file:
                    if re.search(rf'^{chr_addition}{nochr_chrom_regexp}', line):
                        line_list = re.split('\t', line)
                        spliceai_max_score = line_list[3] if float(line_list[3]) > float(line_list[4]) else - float(line_list[4])
                        bedgraph_file.write('{0}\t{1}\t{2}\t{3}\n'.format(chrom, int(line_list[1]) - 1, line_list[1], spliceai_max_score))
    return 'ok'


def translate_yn_to_bool(yn_value):
    if yn_value == 'Yes' or \
            yn_value == 'yes' or \
            yn_value == 'y':
        return True
    return False


def get_oncokb_genes_info(gene_symbol):
    oncokb_genes = open(local_files['oncokb_genes']['abs_path'], 'r')
    # if the list becomes too long, store id directly in DB
    oncokb_dict = {
        'is_oncogene': False,
        'is_tumor_suppressor': False
    }
    for line in oncokb_genes:
        if re.search(f'^{gene_symbol}', line):
            # get data
            oncokb_list = re.split('\t', line)
            # print(oncokb_list[['external_tools']['OncoKBGenes']['is_cancer_gene_col']])
            oncokb_dict['is_oncogene'] = translate_yn_to_bool(oncokb_list[int(external_tools['OncoKBGenes']['is_cancer_gene_col'])])
            oncokb_dict['is_tumor_suppressor'] = translate_yn_to_bool(oncokb_list[int(external_tools['OncoKBGenes']['is_tumor_suppressor_gene_col'])])
            return oncokb_dict
    return oncokb_dict


def is_frog_gene(hgnc_id):
    try:
        json_file = open(local_files['frog_gene_list']['abs_path'], 'r')
    except IOError:
        return False
    frog_gene_list = json.load(json_file)
    # print(frog_gene_list)
    for elem in frog_gene_list:
        if elem == 'genes':
            for gene in frog_gene_list[elem]:
                # print(gene['hgnc_id'])
                if gene['hgnc_id'] == 'HGNC:{0}'.format(hgnc_id):
                    return True
    return False


def frog_variant_link(hgnc_id, nc_var):
    frog_api_header = api_agent
    frog_api_header['Authorization'] = 'Bearer {0}'.format(get_frog_token())
    # frog_api_header['API-Key'] = get_frog_token()
    # print(frog_api_header)
    try:
        is_frog_var = json.loads(
            http.request(
                'GET',
                '{0}/api/variants/HGNC:{1}/{2}'.format(urls['frog_api'], hgnc_id, nc_var),
                headers=frog_api_header,
                timeout=urllib3.Timeout(connect=10, read=60)
            ).data.decode('utf-8')
        )
        # print(is_frog_var)
        # print('{0}/api/variants/{1}/{2}'.format(urls['frog_api'], hgnc_id, nc_var),)
        if ('id' in is_frog_var and \
                is_frog_var['id'] == nc_var) or \
                'error' in is_frog_var:
            return is_frog_var
    except Exception:
        return {'error': 'FrOG APi unreachable or unusual response'}


def get_transcript_road_signs(gene_symbol, gene_info, db=None):
    # get refseq select, mane, etc from vv json file
    no_vv_file = 0
    transcript_road_signs = {}
    try:
        json_file = open('{0}{1}.json'.format(  # lgtm [py/path-injection]
            local_files['variant_validator']['abs_path'],
            gene_symbol
        ))
    except IOError:
        no_vv_file = 1
    if no_vv_file == 0:
        try:
            vv_json = json.load(json_file)
        finally:
            json_file.close()
        if 'error' in vv_json \
            or ('message' in vv_json and
                vv_json['message'] == 'Internal Server Error'):
            no_vv_file = 1
            if db:
                curs = db.cursor(cursor_factory=psycopg2.extras.DictCursor)
                curs.execute(
                    """
                    UPDATE gene
                    SET variant_creation = 'not_in_vv_json'
                    WHERE gene_symbol = %s
                        AND variant_creation <> 'not_in_vv_json'
                    """,
                    (gene_symbol,)
                )
                db.commit()
        if no_vv_file == 0:
            for vv_transcript in vv_json['transcripts']:
                for res in gene_info:
                    # need to check vv isoforms against MD isoforms to keep only relevant ones
                    if vv_transcript['reference'] == res['refseq']:
                        if 'mane_select' in vv_transcript['annotations'] and \
                                'mane_plus_clinical' in vv_transcript['annotations'] and \
                                'refseq_select' in vv_transcript['annotations']:
                            transcript_road_signs[res['refseq']] = {
                                'mane_select': vv_transcript['annotations']['mane_select'],
                                'mane_plus_clinical': vv_transcript['annotations']['mane_plus_clinical'],
                                'refseq_select': vv_transcript['annotations']['refseq_select']
                            }
            return transcript_road_signs
        else:
            transcript_road_signs['error'] = 'Error in vv file'
            return transcript_road_signs
    else:
        transcript_road_signs['error'] = 'IOError w/ vv file'
        return transcript_road_signs


def is_coding_gene(db, gene_symbol, gene_info=None):
    # check all transcript for a given gene and returns whether one of them is coding or not
    if not gene_info:
        curs = db.cursor(cursor_factory=psycopg2.extras.DictCursor)
        curs.execute(
            """
            SELECT gene_symbol, refseq, variant_creation
            FROM gene
            WHERE gene_symbol = %s
            ORDER BY number_of_exons DESC
            """,
            (gene_symbol,)
        )  # get all isoforms
        gene_info = curs.fetchall()
    for transcript in gene_info:
        if transcript['refseq'].startswith('NM_'):
            return True
    return False


def check_position_in_bed(bed_file_path, chrom, pos_1_indexed, strand):
    """
    Check if a position is included in a bed file
    Returns True if so, otherwise false
    """
    # convert pos to pos -1 for bed
    pos_0_indexed =int(pos_1_indexed) - 1

    try:
        with open(bed_file_path, 'r') as f:
            for line in f:
                if line.startswith('#') or not line.strip():
                    continue
                
                parts = line.strip().split('\t')
                if len(parts) < 3:
                    continue
                
                bed_chrom = parts[0]
                bed_start = int(parts[1])
                bed_end = int(parts[2])
                bed_strand = parts[5]
                
                # check chromosome and interval
                if bed_chrom == 'chr{0}'.format(chrom):
                    # BED logic : start included, end excluded
                    if bed_start <= pos_0_indexed < bed_end and \
                        bed_strand == strand:
                            return True
        return False
    except (FileNotFoundError, PermissionError):
        print("Fichier {0} inaccessible.".format(bed_file_path))
        return False


def to_float(value):
    """Safely convert a value to float, returning np.nan on failure."""
    if not value:
        return None
    try:
        return round(float(value), 4)
    except (ValueError, TypeError):
        return None


def ms_vis_parse_variant_record(variant, gene_symbol, refseq):
    """
    Helper function to parse a single variant record (from cyvcf2 or a dictionary).
    Returns a list of variant data dictionaries (one for each relevant transcript).
    code copied from https://github.com/JMdeSteAgathe/missense_visual/blob/main/app.py function parse_variant_record
    """
    parsed_variants = []
    info_dict = variant.INFO
    chrom, pos, ref, alt = variant.CHROM, variant.POS, variant.REF, ','.join(variant.ALT)
    variant_id = str(variant.ID) if variant.ID else None
    bcsq_string = info_dict.get('BCSQ')
    if bcsq_string is None:
        return []
    for entry in bcsq_string.split(','):
        fields = entry.split('|')
        if len(fields) < 6:
            continue
        consequence, entry_gene, entry_transcript, biotype, strand, aa_change = fields[0:6]
        if consequence != 'missense' or entry_gene != gene_symbol or not aa_change:
            continue
        
        match = re.match(r'(\d+)', aa_change)
        if not match:
            continue
        
        aa_position = int(match.group(1))
        variant_data = {
            'chrom': chrom, 'pos': pos, 'ref': ref, 'alt': alt,
            'variant_id': variant_id,
            'gene': entry_gene, 'transcript': refseq, 'biotype': biotype,
            'aa_position': aa_position, 'aa_change': aa_change,
            'AC_joint': info_dict.get('AC_joint', 0),
            'AC_genomes': info_dict.get('AC_genomes', 0),
            'nhomalt_joint': info_dict.get('nhomalt_joint', 0),
            'nhomalt_genomes': info_dict.get('nhomalt_genomes', 0),
            # Convert all scores to float
            'revel': to_float(info_dict.get('REVEL')),
            'alphamissense': to_float(info_dict.get('am_pathogenicity')),
            'cadd': to_float(info_dict.get('cadd_v1.7')),
            'MPC': to_float(info_dict.get('MPC')),
            'mistic': to_float(info_dict.get('MISTIC_score')),
            'mistic_pred': info_dict.get('MISTIC_pred'),  # Keep as string
            'popEVE': to_float(info_dict.get('popEVE')),
            'bayesdel': to_float(info_dict.get('BayesDel_nsfp33a_noAF')),
            'VARITY_R_LOO': to_float(info_dict.get('VARITY_R_LOO')),
            # === CLINVAR SPECIFIC FIELDS ===
            'CLNDN': info_dict.get('CLNDN'),
            'CLNREVSTAT': info_dict.get('CLNREVSTAT'),
            'CLNSIG': info_dict.get('CLNSIG')
        }
        parsed_variants.append(variant_data)
    return parsed_variants

## Deprecated - function managed by missense_visual API, not used in MobiDetails anymore

# def ms_vis_parse_gene_variant_record(vcf_file, chrom, start, end, gene_symbol, refseq):
#     """
#     Parse VCF file for a specific gene using coordinates.
#     """
#     variants = []
#     vcf = VCF(vcf_file)
#     region = "{0}:{1}-{2}".format(chrom, start, end)
    
#     for variant in vcf(region):
#         variants.extend(ms_vis_parse_variant_record(variant, gene_symbol, refseq))
#     return variants