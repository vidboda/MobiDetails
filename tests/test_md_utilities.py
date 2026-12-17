# import os
import re
import pytest
import psycopg2
import json
from flask import g, request
from MobiDetailsApp import md_utilities
# python 3.9 style
# from .test_ajax import get_db
# python 3.6 style
from test_ajax import get_db
from test_api import get_generic_api_key

# app_path = os.path.dirname(os.path.realpath(__file__))

#individual test:
# pytest tests/test_md_utilities.py::test_get_pos_splice_site

@pytest.mark.parametrize(('resource_dir', 'regexp', 'excluded_date'), (
    ('{0}{1}'.format(md_utilities.app_path, md_utilities.local_files['clingen_criteria_specification']['rel_path']), r'clingenCriteriaSpec_(\d+).json', None),
    ('{0}{1}'.format(md_utilities.app_path, md_utilities.local_files['clingen_criteria_specification']['rel_path']), r'clingenCriteriaSpec_(\d+).json', 20230307),
    ('{0}{1}'.format(md_utilities.app_path, md_utilities.local_files['clinvar_hg38']['rel_path']), r'clinvar_(\d+).vcf.gz', None),
    ('{0}{1}'.format(md_utilities.app_path, md_utilities.local_files['clinvar_hg38']['rel_path']), r'clinvar_(\d+).vcf.gz', 20230311),
))
def test_get_resource_current_version(resource_dir, regexp, excluded_date):
    assert re.search(r'^\d+$', md_utilities.get_resource_current_version(resource_dir, regexp, excluded_date))
    assert re.search(r'^\d+$', md_utilities.get_resource_current_version(resource_dir, regexp))


@pytest.mark.parametrize(('variant_in', 'variant_out'), (
    ('p.Arg34*', 'Arg34*'),
    ('P.Arg34*', 'Arg34*'),
    ('c.100C>T', '100C>T'),
    ('c.100c>t', '100C>T'),
    ('C.100c>t', '100C>T'),
    ('g.6160C>T', '6160C>T'),
    ('G.6160C>T', '6160C>T'),
    ('g.6160c>T', '6160C>T'),
    ('p.(Arg34*)', 'Arg34*'),
    ('p.(Arg34*', 'Arg34*'),
    ('p.(Arg34=', 'Arg34='),
    ('c.2447_2461del', '2447_2461del'),
    ('c.2447_2461delGAGGGAGGGGAAGTA', '2447_2461del'),
    ('c.2447_2461delGAGGGAggGGAAGTA', '2447_2461del'),
    ('c.2447_2461delGAGGGAGGGGAAGTAinsA', '2447_2461delinsA'),
    ('c.2447_2461delGAGGGAGGGGAAGTAinsa', '2447_2461delinsA'),
    ('c.2447_2461dupGAGGGAGGGGAAGTA', '2447_2461dup'),
    ('c.2447_2461dupGAGGGaGGGGAAGTA', '2447_2461dup'),
    ('c.2447_2461dup', '2447_2461dup'),
))
def test_clean_var_name(client, variant_in, variant_out):
    test_var = md_utilities.clean_var_name(variant_in)
    assert test_var == variant_out


@pytest.mark.parametrize(('variant_in', 'variant_out'), (
    ('p.R34X', 'Arg34Ter'),
    ('p.(R34*', 'Arg34Ter'),
    ('p.R34_E65del', 'Arg34_Glu65del'),
    ('p.(R34Y)', 'Arg34Tyr'),
    ('p.(R34_E65del)', 'Arg34_Glu65del'),
    ('p.(R34=', 'Arg34=')
))
def test_one2three_fct(client, variant_in, variant_out):
    test_var = md_utilities.one2three_fct(variant_in)
    assert test_var == variant_out


@pytest.mark.parametrize(('variant_in', 'variant_out'), (
    ('p.Arg34X', 'R34*'),
    ('p.Arg34del', 'R34del'),
    ('p.Arg34Ter', 'R34*'),
    ('p.(Arg34*', 'R34*'),
    ('p.Arg34_Glu65del', 'R34_E65del'),
    ('p.(Arg34tyr)', 'R34Y'),
    ('p.(Arg34_Glu65del)', 'R34_E65del'),
    ('p.(Arg34=', 'R34='),
    ('p.Leu34del', 'L34del'),
    ('p.(Met120SerfsTer40)', 'M120fs'),
))
def test_three2one_fct(client, variant_in, variant_out):
    test_var = md_utilities.three2one_fct(variant_in)
    print(test_var)
    assert test_var == variant_out


@pytest.mark.parametrize(('chr_name', 'genome', 'ncbi_name'), (
    ('CHR12', 'hg19', 'NC_000012.11'),
    ('cHr12', 'hg19', 'NC_000012.11'),
    ('chrX', 'hg19', 'NC_000023.10'),
    ('chrM', 'hg19', None),
    ('chrX', 'hg38', 'NC_000023.11'),
    ('CHR12', 'hg38', 'NC_000012.12'),
    ('cHr12', 'hg38', 'NC_000012.12'),
    ('cHr12', 'hg38', 'NC_000012.12')
))
def test_get_ncbi_chr_name(client, app, chr_name, genome, ncbi_name):
    with app.app_context():
        db_pool, db = get_db()
        ncbi_test = md_utilities.get_ncbi_chr_name(db, chr_name, genome)
        db_pool.putconn(db)
        assert ncbi_test[0] == ncbi_name


@pytest.mark.parametrize(('chr_name', 'genome', 'ncbi_name'), (
    ('12', 'hg19', 'NC_000012.11'),
    ('X', 'hg19', 'NC_000023.10'),
    ('X', 'hg38', 'NC_000023.11'),
    ('12', 'hg38', 'NC_000012.12')
))
def test_get_common_chr_name(client, app, chr_name, genome, ncbi_name):
    with app.app_context():
        db_pool, db = get_db()
        res_test = md_utilities.get_common_chr_name(db, ncbi_name)
        db_pool.putconn(db)
        assert res_test == [chr_name, genome]


@pytest.mark.parametrize(('chr_name', 'valid'), (
    ('CHR12', True),
    ('cHr12', True),
    ('chx21', False),
    ('chrM', True),
    ('chrM1', False),
))
def test_is_valid_full_chr(client, chr_name, valid):
    valid_test = md_utilities.is_valid_full_chr(chr_name)
    assert valid_test == valid


@pytest.mark.parametrize(('chr_name', 'short_name'), (
    ('CHR12', '12'),
    ('cHr12', '12'),
    ('chr21', '21'),
    ('chrM', 'M'),
    ('M1', None),
))
def test_get_short_chr_name(client, chr_name, short_name):
    valid_test = md_utilities.get_short_chr_name(chr_name)
    assert valid_test == short_name


@pytest.mark.parametrize(('chr_name', 'valid'), (
    ('12', True),
    ('2', True),
    ('x', False),
    ('M', True),
    ('M1', False),
))
def test_is_valid_chr(client, chr_name, valid):
    valid_test = md_utilities.is_valid_chr(chr_name)
    assert valid_test == valid


@pytest.mark.parametrize(('chr_name', 'valid'), (
    ('NC_000002.11', True),
    ('NC_000015.9', True),
    ('Nc_000015.9', True),
    ('NC_000021.a', False),
    ('NC_000024.10', True),
))
def test_is_valid_ncbi_chr(client, chr_name, valid):
    assert md_utilities.is_valid_ncbi_chr(chr_name) == valid


@pytest.mark.parametrize(('genome_version', 'result'), (
    ('hg19', 'hg19'),
    ('Hg19', 'hg19'),
    ('hG38', 'hg38'),
    ('GRCh37', 'hg19'),
    ('GrCH38', 'hg38'),
    ('csjfkze', 'wrong_genome_input'),
    ('hg12', 'wrong_genome_input'),
    ('GRCHx38', 'wrong_genome_input'),
))
def test_translate_genome_version(genome_version, result):
    assert md_utilities.translate_genome_version(genome_version) == result


@pytest.mark.parametrize(('vcf_str', 'chr', 'pos', 'ref', 'alt'), (
    ('1-216247118-C-A', '1', 216247118, 'C', 'A'),
    ('1-216247118-C-', None, None, None, None),
    ('chr1-216247118-C-A', '1', 216247118, 'C', 'A'),
    ('ChR1-216247118-C-a', '1', 216247118, 'C', 'A'),
    ('1-216247118-C-1', None, None, None, None),
    ('1-216247118-C-TAGCTA', '1', 216247118, 'C', 'TAGCTA'),
    ('1-216247118-C-TagcTa', '1', 216247118, 'C', 'TAGCTA'),
    ('1_216247118_C_TAGCTA', '1', 216247118, 'C', 'TAGCTA'),
    ('1-216247118:C_TagcTa', '1', 216247118, 'C', 'TAGCTA'),
))
def test_decompose_vcf_str(vcf_str, chr, pos, ref, alt):
    assert  md_utilities.decompose_vcf_str(vcf_str) == (chr, pos, ref, alt)


@pytest.mark.parametrize(('refseq', 'result'), (
    ('NM_206933.2', 'c'),
    ('NR_023343.3', 'n'),
    ('NC_000012.2', False),
))
def test_get_var_beginning(refseq, result):
    assert md_utilities.get_var_beginning(refseq) == result


# @pytest.mark.parametrize(('full_transcript', 'result'), (
#     ('NM_001005484.2', ('NM_001005484', 2)),
#     ('NM_001005484.240', (None, None)),
#     ('XM_001005484.2', (None, None)),
# ))
@pytest.mark.parametrize(('full_transcript', 'transcript', 'version'), (
    ('NM_001005484.2', 'NM_001005484', 2),
    ('NR_023343.3', 'NR_023343', 3),
    ('NM_001005484.240', None, None),
    ('XM_001005484.2', None, None),
))
def test_decompose_transcript(full_transcript, transcript, version):
    print(full_transcript)
    assert md_utilities.decompose_transcript(full_transcript) == (transcript, version)


@pytest.mark.parametrize(('var', 'result'), (
    ('*145C>T', '3UTR'),
    ('145del', 'exon'),
    ('145dup', 'exon'),
    ('145-3C>T', 'intron'),
    ('145+3C>T', 'intron'),
    ('-145C>T', '5UTR'),
    ('145_148del', 'exon'),
    ('145dup', 'exon'),
    ('145-18_145-8del', 'intron'),
    ('-145_-112del', '5UTR'),
    ('*145del', '3UTR'),
    ('-145-112del', 'intron'),
    ('*145+112del', 'intron'),
    ('-145-112_-145-108del', 'intron'),
))
def test_get_var_genic_csq(var, result):
    assert md_utilities.get_var_genic_csq(var) == result


@pytest.mark.parametrize(('new_csq', 'old_csq', 'result'), (
    ('exon', 'exon', True),
    ('exon', 'intron', True),
    ('exon', '5UTR', True),
    ('intron', 'exon', False),
    ('intron', '5UTR', True),
    ('5UTR', '5UTR', True),
    ('intron', 'intron', True),
    ('5UTR', 'exon', False),
    ('5UTR', 'intron', False),
    ('3UTR', 'intron', False),
    ('3UTR', 'exon', False),
    ('intron', '3UTR', True),
    ('exon', '3UTR', True),
    ('5UTR', '3UTR', True),
    ('3UTR', '5UTR', True),
))
def test_is_higher_genic_csq(new_csq, old_csq, result):
    assert md_utilities.is_higher_genic_csq(new_csq, old_csq) == result


@pytest.mark.parametrize(('pos', 'positions', 'result'), (
    (216422237, {'segment_start': 216422540, 'segment_end': 216421852, 'segment_size': 689}, ['acceptor', 304]),
    (34007866, {'segment_start': 34008050, 'segment_end': 34007773, 'segment_size': 278}, ['donor', 94]),
    (77201595, {'segment_start': 77201448, 'segment_end': 77201638, 'segment_size': 191}, ['donor', 44]),
    (77183093, {'segment_start': 77183068, 'segment_end': 77183157, 'segment_size': 90}, ['acceptor', 26])
))
def test_get_pos_splice_site(pos, positions, result):
    dist = md_utilities.get_pos_splice_site(pos, positions)
    assert dist == result


@pytest.mark.parametrize(('name', 'return_value'), (
    ('1524+37C>T', [37, '+']),
    ('1258+59_1258+61del', [59, '+']),
    ('1258-589_1258-587del', [587, '-']),
    ('51437-4_51444del', [1, '-']),
    ('-385-172_-385-166delinsATT', [166, '-'])
))
def test_get_pos_splice_site_intron(client, app, name, return_value):
    dist = md_utilities.get_pos_splice_site_intron(name)
    assert dist == return_value


@pytest.mark.parametrize(('pos', 'positions', 'result'), (
    (216422237, {'segment_start': 216422540, 'segment_end': 216421852, 'segment_size': 689}, [288, 689]),
    (34007866, {'segment_start': 34008050, 'segment_end': 34007773, 'segment_size': 278}, [333, 278]),
    (77201595, {'segment_start': 77201448, 'segment_end': 77201638, 'segment_size': 191}, [355, 191]),
    (77183093, {'segment_start': 77183068, 'segment_end': 77183157, 'segment_size': 90}, [258, 90])
))
def test_get_pos_exon_canvas(pos, positions, result):
    canvas = md_utilities.get_pos_exon_canvas(pos, positions)
    assert canvas == result


@pytest.mark.parametrize(('positions', 'result'), (
    ({'gene_symbol': 'AMACR', 'refseq': 'NM_001167595.2', 'number': 1}, ["5'", "UTR", "intron", 1]),
    ({'gene_symbol': 'USH2A', 'refseq': 'NM_206933.4', 'number': 13}, ["intron", 12, "intron", 13]),
    ({'gene_symbol': 'MYO7A', 'refseq': 'NM_000260.4', 'number': 49}, ["intron", 48, "3'", "UTR"]),
    ({'gene_symbol': 'GJB2', 'refseq': 'NM_004004.6', 'number': 2}, ["intron", 1, "3'", "UTR"]),
    ({'gene_symbol': 'CDH23', 'refseq': 'NM_022124.6', 'number': 69}, ["intron", 68, "intron", 69])
))
def test_get_exon_neighbours(app, positions, result):
    with app.app_context():
        db_pool, db = get_db()
        neighbours = md_utilities.get_exon_neighbours(db, positions)
        db_pool.putconn(db)
        assert neighbours == result


@pytest.mark.parametrize(('positions', 'chrom', 'strand', 'result'), (
    ({'gene_symbol': 'AMACR', 'refseq': 'NM_001167595.2', 'number': 1, 'segment_start': 34008050, 'segment_end': 34007773}, '5', '-', 'AGTTTCCTTCAGCGGGGCACTGGGAAGCGCCATGGCACTGCAGGGCATCTCGGTCGTGGAGCTGTCCGGCCTGGCCCCGGGCCCGTTCTGTGCTATGGTCCTGGCTGACTTCGGGGCGCGTGTGGTACGCGTGGACCGGCCCGGCTCCCGCTACGACGTGAGCCGCTTGGGCCGGGGCAAGCGCTCGCTAGTGCTGGACCTGAAGCAGCCGCGGGGAGCCGCCGTGCTGCGGCGTCTGTGCAAGCGGTCGGATGTGCTGCTGGAGCCCTTCCGCCGCG'),
    ({'gene_symbol': 'USH2A', 'refseq': 'NM_206933.4', 'number': 13, 'segment_start': 216247226, 'segment_end': 216246585}, '1', '-', 'GGCTTAGGTGTGATCATTGCAATTTTGGATTTAAATTTCTCCGAAGCTTTAATGATGTTGGATGTGAGCCCTGCCAGTGTAACCTCCATGGCTCAGTGAACAAATTCTGCAATCCTCACTCTGGGCAGTGTGAGTGCAAAAAAGAAGCCAAAGGACTTCAGTGTGACACCTGCAGAGAAAACTTTTATGGGTTAGATGTCACCAATTGTAAGGCCTGTGACTGTGACACAGCTGGATCCCTCCCTGGGACTGTCTGTAATGCTAAGACAGGGCAGTGCATCTGCAAGCCCAATGTTGAAGGGAGACAGTGCAATAAATGTTTGGAGGGAAACTTCTACCTACGGCAAAATAATTCTTTCCTCTGTCTGCCTTGCAACTGTGATAAGACTGGGACAATAAATGGCTCTCTGCTGTGTAACAAATCAACAGGACAATGTCCTTGCAAATTAGGGGTAACAGGTCTTCGCTGTAATCAGTGTGAGCCTCACAGGTACAATTTGACCATTGACAATTTTCAACACTGCCAGATGTGTGAGTGTGATTCCTTGGGGACATTACCTGGGACCATTTGTGACCCAATCAGTGGCCAGTGCCTGTGTGTGCCTAATCGTCAAGGAAGAAGGTGTAATCAGTGTCAACCAG'),
    ({'gene_symbol': 'MYO7A', 'refseq': 'NM_000260.4', 'number': 49, 'segment_start': 77214607, 'segment_end': 77215241}, '11', '+', 'GGCTACAAGATGGATGACCTCCTGACTTCCTACATTAGCCAGATGCTCACAGCCATGAGCAAACAGCGGGGCTCCAGGAGCGGCAAGTGAACAGTCACGGGGAGGTGCTGGTTCCATGCCTGCTCTCGAGGCAGCAGTGGGTTCAGGCCCATCAGCTACCCCTGCAGCTGGGGAAGACTTATGCCATCCCGGCAGCGAGGCTGGGCTGGCCAGCCACCACTGACTATACCAACTGGGCCTCTGATGTTCTTCCAGTGAGGCATCTCTCTGGGATGCAGAACTTCCCTCCATCCACCCCTCTGGCACCTGGGTTGGTCTAATCCTAGTTTGCTGTGGCCTTCCCGGTTGTGAGAGCCTGTGATCCTTAGATGTGTCTCCTGTTTCAGACCAGCCCCACCATGCAACTTCCTTTGACTTTCTGTGTACCACTGGGATAGAGGAATCAAGAGGACAATCTAGCTCTCCATACTTTGAACAACCAAATGTGCATTGAATACTCTGAAACCGAAGGGACTGGATCTGCAGGTGGGATGAGGGAGACAGACCACTTTTCTATATTGCAGTGTGAATGCTGGGCCCCTGCTCAAGTCTACCCTGATCACCTCAGGGCATAAAGCATGTTTCATTCTCTGGCC'),
    ({'gene_symbol': 'GJB2', 'refseq': 'NM_004004.6', 'number': 2, 'segment_start': 20189603, 'segment_end': 20187470}, '13', '-', 'AGCAAACCGCCCAGAGTAGAAGATGGATTGGGGCACGCTGCAGACGATCCTGGGGGGTGTGAACAAACACTCCACCAGCATTGGAAAGATCTGGCTCACCGTCCTCTTCATTTTTCGCATTATGATCCTCGTTGTGGCTGCAAAGGAGGTGTGGGGAGATGAGCAGGCCGACTTTGTCTGCAACACCCTGCAGCCAGGCTGCAAGAACGTGTGCTACGATCACTACTTCCCCATCTCCCACATCCGGCTATGGGCCCTGCAGCTGATCTTCGTGTCCACGCCAGCGCTCCTAGTGGCCATGCACGTGGCCTACCGGAGACATGAGAAGAAGAGGAAGTTCATCAAGGGGGAGATAAAGAGTGAATTTAAGGACATCGAGGAGATCAAAACCCAGAAGGTCCGCATCGAAGGCTCCCTGTGGTGGACCTACACAAGCAGCATCTTCTTCCGGGTCATCTTCGAAGCCGCCTTCATGTACGTCTTCTATGTCATGTACGACGGCTTCTCCATGCAGCGGCTGGTGAAGTGCAACGCCTGGCCTTGTCCCAACACTGTGGACTGCTTTGTGTCCCGGCCCACGGAGAAGACTGTCTTCACAGTGTTCATGATTGCAGTGTCTGGAATTTGCATCCTGCTGAATGTCACTGAATTGTGTTATTTGCTAATTAGATATTGTTCTGGGAAGTCAAAAAAGCCAGTTTAACGCATTGCCCAGTTGTTAGATTAAGAAATAGACAGCATGAGAGGGATGAGGCAACCCGTGCTCAGCTGTCAAGGCTCAGTCGCTAGCATTTCCCAACACAAAGATTCTGACCTTAAATGCAACCATTTGAAACCCCTGTAGGCCTCAGGTGAAACTCCAGATGCCACAATGGAGCTCTGCTCCCCTAAAGCCTCAAAACAAAGGCCTAATTCTATGCCTGTCTTAATTTTCTTTCACTTAAGTTAGTTCCACTGAGACCCCAGGCTGTTAGGGGTTATTGGTGTAAGGTACTTTCATATTTTAAACAGAGGATATCGGCATTTGTTTCTTTCTCTGAGGACAAGAGAAAAAAGCCAGGTTCCACAGAGGACACAGAGAAGGTTTGGGTGTCCTCCTGGGGTTCTTTTTGCCAACTTTCCCCACGTTAAAGGTGAACATTGGTTCTTTCATTTGCTTTGGAAGTTTTAATCTCTAACAGTGGACAAAGTTACCAGTGCCTTAAACTCTGTTACACTTTTTGGAAGTGAAAACTTTGTAGTATGATAGGTTATTTTGATGTAAAGATGTTCTGGATACCATTATATGTTCCCCCTGTTTCAGAGGCTCAGATTGTAATATGTAAATGGTATGTCATTCGCTACTATGATTTAATTTGAAATATGGTCTTTTGGTTATGAATACTTTGCAGCACAGCTGAGAGGCTGTCTGTTGTATTCATTGTGGTCATAGCACCTAACAACATTGTAGCCTCAATCGAGTGAGACAGACTAGAAGTTCCTAGTGATGGCTTATGATAGCAAATGGCCTCATGTCAAATATTTAGATGTAATTTTGTGTAAGAAATACAGACTGGATGTACCACCAACTACTACCTGTAATGACAGGCCTGTCCAACACATCTCCCTTTTCCATGACTGTGGTAGCCAGCATCGGAAAGAACGCTGATTTAAAGAGGTCGCTTGGGAATTTTATTGACACAGTACCATTTAATGGGGAGGACAAAATGGGGCAGGGGAGGGAGAAGTTTCTGTCGTTAAAAACAGATTTGGAAAGACTGGACTCTAAAGTCTGTTGATTAAAGATGAGCTTTGTCTACTTCAAAAGTTTGTTTGCTTACCCCTTCAGCCTCCAATTTTTTAAGTGAAAATATAGCTAATAACATGTGAAAAGAATAGAAGCTAAGGTTTAGATAAATATTGAGCAGATCTATAGGAAGATTGAACCTGAATATTGCCATTATGCTTGACATGGTTTCCAAAAAATGGTACTCCACATATTTCAGTGAGGGTAAGTATTTTCCTGTTGTCAAGAATAGCATTGTAAAAGCATTTTGTAATAATAAAGAATAGCTTTAATGATATGCTTGTAACTAAAATAATTTTGTAATGTATCAAATACATTTAAAACATTAAAATATAATCTCTATAATAA'),
    ({'gene_symbol': 'CDH23', 'refseq': 'NM_022124.6', 'number': 69, 'segment_start': 71813244, 'segment_end': 71813348}, '10', '+', 'GGCTCGCTGCTGAAGGTGGTCCTGGAGGATTACCTGCGGCTCAAAAAGCTCTTTGCACAGCGGATGGTGCAAAAAGCCTCCTCCTGCCACTCCTCCATCTCTGAG')
))
def test_get_exon_sequence(positions, chrom, strand, result):
    sequence = md_utilities.get_exon_sequence(positions, chrom, strand)
    print(sequence)
    assert sequence == result


@pytest.mark.parametrize(('var_cdna', 'result'), (
    ('158C>T', '158'),
    ('c.158C>T', None),
    ('158H>T', None),
))
def test_get_exonic_substitution_position(var_cdna, result):
    assert md_utilities.get_exonic_substitution_position(var_cdna) == result


@pytest.mark.parametrize(('var_cdna', 'result'), (
    ('158C>T', 'C>T'),
    ('158-1C>T', 'C>T'),
    ('c.158C>T', 'C>T'),
    ('158H>T', None),
))
def test_get_substitution_nature(var_cdna, result):
    assert md_utilities.get_substitution_nature(var_cdna) == result


@pytest.mark.parametrize(('positions', 'var_gpos', 'var_c', 'result'), (
    ({'segment_start': 34008050}, 34007866, '154T>C', -31), # NM_001167595 exon 1
    ({'segment_start': 216247226}, 216247118, '2276G>T', 2168), # NM_206933 exon 13
    ({'segment_start': 77214607}, 77214617, '6569T>C', 6559), # NM_000260 exon 49
    ({'segment_start': 20189603}, 20189368, '214T>C', -22), # NM_004004 exon 2
    ({'segment_start': 71813244}, 71813280, '9670C>T', 9634) # NM_022124 exon 69
))
def test_get_exon_first_nt_cdna_position(positions, var_gpos, var_c, result):
    assert md_utilities.get_exon_first_nt_cdna_position(positions, var_gpos, var_c) == result


@pytest.mark.parametrize(('variant_in', 'aa_pos'), (
    ('Arg34X', ('34', '34')),
    ('Arg34del', ('34', '34')),
    ('Arg34Ter', ('34', '34')),
    ('Arg34*', ('34', '34')),
    ('Arg34_Glu65del', ('34', '65')),
    ('Glu35Arg', ('35', '35')),
    ('His3417_Gly3425dup', ('3417', '3425')),
    ('Arg34=', ('34', '34'))
))
def test_get_aa_position(variant_in, aa_pos):
    aa = md_utilities.get_aa_position(variant_in)
    assert aa == aa_pos


@pytest.mark.parametrize(('username', 'user_id'), (
    ('mobidetails', 4),
    ('davidbaux', 3),
    ('fake_username', None),
))
def test_get_user_id(app, username, user_id):
    with app.app_context():
        db_pool, db = get_db()
        test_user_id = md_utilities.get_user_id(username, db)
        db_pool.putconn(db)
        print(test_user_id)
        assert test_user_id == user_id


@pytest.mark.parametrize(('acmg_classes', 'lovd_class'), (
    ([{'acmg_class': 1},{'acmg_class': 2}], 'Likely benign'),
    ([{'acmg_class': 2},{'acmg_class': 1}], 'Likely benign'),
    ([{'acmg_class': 1},{'acmg_class': 2},{'acmg_class': 3}], 'VUS'),
    ([{'acmg_class': 1},{'acmg_class': 5},{'acmg_class': 3}], 'VUS'),
    ([{'acmg_class': 4},{'acmg_class': 5}], 'Likely Pathogenic'),
    ([{'acmg_class': 5},{'acmg_class': 4}], 'Likely Pathogenic'),
    ([{'acmg_class': 4},{'acmg_class': 3},{'acmg_class': 5}], 'VUS'),
    ([{'acmg_class': 4},{'acmg_class': 1}], 'Conflicting'),
    ([{'acmg_class': 1},{'acmg_class': 4}], 'Conflicting'),
    ([{'acmg_class': 4},{'acmg_class': 1},{'acmg_class': 2},{'acmg_class': 5}], 'Conflicting'),
    ([{'acmg_class': 2},{'acmg_class': 5},{'acmg_class': 4}], 'Conflicting'),
    ([{'acmg_class': 2},{'acmg_class': 5},{'acmg_class': 4},{'acmg_class': 3}], 'VUS'),
    ([{'acmg_class': 1}], 'Benign'),
    ([{'acmg_class': 2}], 'Likely benign'),
    ([{'acmg_class': 3}], 'VUS'),
    ([{'acmg_class': 4}], 'Likely Pathogenic'),
    ([{'acmg_class': 5}], 'Pathogenic'),
    ([{'acmg_class': 8}], None),
    ([{'acmg_class': 'ldhe'}], None),
    ([{'acmg_classe': 'ldhe'}], None),
    ([1], None),
    (1, None)
))
def test_define_lovd_class(app, acmg_classes, lovd_class):
    with app.app_context():
        db_pool, db = get_db()
        test_lovd_class = md_utilities.define_lovd_class(acmg_classes, db)
        db_pool.putconn(db)
        assert test_lovd_class == lovd_class


@pytest.mark.parametrize(('acmg_class', 'lovd_class'), (
    (1, 'Benign'),
    (2, 'Likely benign'),
    (3, 'VUS'),
    (4, 'Likely Pathogenic'),
    (5, 'Pathogenic'),
    (6, 'Unknown'),
    ('ae', None),
    (None, None),
    (0, None),
))
def test_acmg2lovd(app, acmg_class, lovd_class):
    with app.app_context():
        db_pool, db = get_db()
        test_lovd_class = md_utilities.acmg2lovd(acmg_class, db)
        db_pool.putconn(db)
        assert test_lovd_class == lovd_class


var = {
    'chr': '1',
    'pos': '216247118',
    'pos_ref': 'C',
    'pos_alt': 'A'
}
var2 = {
    'chr': '7',
    'pos': '107701183',
    'pos_ref': 'T',
    'pos_alt': 'C'
}
var_spliceai = {
    'chr': '10',
    'pos': '71712814',
    'pos_ref': 'G',
    'pos_alt': 'A'
}
var_spliceai_f = {
    'dna_type': 'substitution',
    'p_name': '?',
    'gene_symbol': 'CDH23'
}
var_f = {
    'dna_type': 'substitution',
    'prot_type': 'missense',
    'p_name': 'Cys759Phe',
    'gene_symbol': 'USH2A',
    'refseq': 'NM_206933.4',
    'variant_size': 1
}
var_f2 = {
    'dna_type': 'substitution',
    'prot_type': 'missense',
    'p_name': 'Leu597Ser',
    'gene_symbol': 'SLC26A4'
}
var_hg19 = {
    'chr': '1',
    'pos': '216420460',
    'pos_ref': 'C',
    'pos_alt': 'A'
}
var_indel = {
    'chr': '6',
    'pos': '32830680',
    'pos_ref': 'CC',
    'pos_alt': 'TT'
}
var_indel_f = {
    'dna_type': 'indel',
    'prot_type': 'missense',
    'p_name': 'Val467Ile'
}
var_indel2 = {
    'chr': '1',
    'pos': '1339622',
    'pos_ref': 'GC',
    'pos_alt': 'CA'
}
var_indel2_f = {
    'dna_type': 'indel',
    'prot_type': 'missense',
    'p_name': 'Cys93Leu'
}
var_prom1 = {
    'chr': '1',
    'pos': '64918',
    'pos_ref': 'T',
    'pos_alt': 'A'
}
var_5utr1 = {
    'chr': '1',
    'pos': '216422351',
    'pos_ref': 'A',
    'pos_alt': 'C'
}
var_5utr1_f = {
    'refseq': 'NM_206933.4',
    'enst': 'ENST00000307340',
    'p_name': 'p.(?)',
    'c_name': '-15T>G'
}
var_3utr1 = {
    'chr': '1',
    'pos': '215625629',
    'pos_ref': 'A',
    'pos_alt': 'T'
}
var_3utr1_f = {
    'dna_type': 'substitution',
    'prot_type': 'unknown',
    'p_name': '?'
}
var_3utr2 = {
    'chr': '7',
    'pos': '117667155',
    'pos_ref': 'G',
    'pos_alt': 'T'
}
var_3utr2_f = {
    'dna_type': 'substitution',
    'prot_type': 'unknown',
    'p_name': '?'
}
var_dup = {
    'chr': '3',
    'pos': '81761551',
    'pos_ref': 'A',
    'pos_alt': 'AG'
}
var_dup_f = {
    'dna_type': 'duplication',
    'prot_type': 'unknown',
    'p_name': '?',
    'gene_symbol': 'GBE1'
}
var_dup_hg19 = {
    'chr': '3',
    'pos': '81810702',
    'pos_ref': 'A',
    'pos_alt': 'AG'
}
var_ss = {
    'chr': '7',
    'pos': '117480148',
    'pos_ref': 'G',
    'pos_alt': 'T'
}
# var_ss_hg19 = {
#     'chr': '7',
#     'pos': '117120202',
#     'pos_ref': 'G',
#     'pos_alt': 'T'
# }
var_ss_f = {
    'dna_type': 'substitution',
    'prot_type': 'unknown',
    'p_name': '?'
}
var_silent = {
    'chr': '5',
    'pos': '112801365',
    'pos_ref': 'A',
    'pos_alt': 'C'
}
var_silent_f = {
    'dna_type': 'substitution',
    'prot_type': 'silent',
    'p_name': 'Ala272='
}


@pytest.mark.parametrize(('tool', 'var', 'expected', 'record_number', 'file_name', 'var_f'), (
    ('biomnis', var, 'NS=22749;AN=45498;AF=0.0035606;AC=162;AC_Het=162;AC_Hom=0;AC_Hom_Ind=0;AF_Het=0.007121;AF_Hom=0', 7, 'biomnis', var_f),
    ('Clinvar', var, 'Pathogenic', 7, 'clinvar_hg38', var_f),
    ('Clinvar', var, '2356', 2, 'clinvar_hg38', var_f),
    # ('dbnsfp', var, '3.94', int(md_utilities.external_tools['CADD']['dbNSFP_value_col']), 'dbnsfp', var_f),
    # ('dbnsfp', var, '23.90', int(md_utilities.external_tools['CADD']['dbNSFP_phred_col']), 'dbnsfp', var_f),
    ('dbnsfp', var, '1.04', int(md_utilities.external_tools['Eigen']['dbNSFP_value_col']), 'dbnsfp', var_f),
    ('dbnsfp', var, '15.52', int(md_utilities.external_tools['Eigen']['dbNSFP_pred_col']), 'dbnsfp', var_f),
    ('dbnsfp', var, '0.0', int(md_utilities.external_tools['SIFT']['dbNSFP_value_col']), 'dbnsfp', var_f),
    ('dbnsfp', var, '1.0', int(md_utilities.external_tools['Polyphen-2']['dbNSFP_value_col_hdiv']), 'dbnsfp', var_f),
    ('dbnsfp', var, '0.999', int(md_utilities.external_tools['Polyphen-2']['dbNSFP_value_col_hvar']), 'dbnsfp', var_f),
    ('dbnsfp', var, '0.815541', int(md_utilities.external_tools['FatHMM-XF']['dbNSFP_value_col']), 'dbnsfp', var_f),
    ('dbnsfp', var2, '-3.456', int(md_utilities.external_tools['popEve']['dbNSFP_value_col']), 'dbnsfp', var_f2),
    ('dbnsfp', var, '0.481614', int(md_utilities.external_tools['BayesDel']['dbNSFP_value_col']), 'dbnsfp', var_f),
    ('dbnsfp', var, '9.39', int(md_utilities.hidden_external_tools['Provean']['dbNSFP_value_col']), 'dbnsfp', var_f),
    # ('dbnsfp', var, '0.000146', int(md_utilities.hidden_external_tools['LRT']['dbNSFP_value_col']), 'dbnsfp', var_f),
    ('dbnsfp', var, '1', int(md_utilities.hidden_external_tools['MutationTaster']['dbNSFP_value_col']), 'dbnsfp', var_f),
    ('dbnsfp', var, '0.883', int(md_utilities.external_tools['ClinPred']['dbNSFP_value_col']), 'dbnsfp', var_f),
    ('dbnsfp', var_indel, '0.0006', int(md_utilities.external_tools['ClinPred']['dbNSFP_value_col']), 'dbnsfp', var_indel_f),
    ('dbnsfp', var_indel, '0.081', int(md_utilities.external_tools['SIFT']['dbNSFP_value_col']), 'dbnsfp', var_indel_f),
    ('AlphaMissense', var_indel, '0.0648', int(md_utilities.external_tools['AlphaMissense']['value_col']), 'alphamissense', var_indel_f),
    ('AlphaMissense', var, '0.9091', int(md_utilities.external_tools['AlphaMissense']['value_col']), 'alphamissense', var_f),
    ('AlphaGenome', var, '1.425', int(md_utilities.external_tools['AlphaGenome']['avi_col']), 'alphagenome', var_f),
    ('REVEL', var_indel, '0.193', int(md_utilities.external_tools['REVEL']['value_col']), 'revel', var_indel_f),
    ('REVEL', var, '0.902', int(md_utilities.external_tools['REVEL']['value_col']), 'revel', var_f),
    ('dbnsfp', var, '1.0888', int(md_utilities.external_tools['MetaSVM-LR']['dbNSFP_value_col_msvm']), 'dbnsfp', var_f),
    ('dbnsfp', var, '0.9471', int(md_utilities.external_tools['MetaSVM-LR']['dbNSFP_value_col_mlr']), 'dbnsfp', var_f),
    ('dbmts', var_3utr1, '0.35', int(md_utilities.external_tools['Eigen']['dbMTS_value_col']), 'dbmts', var_3utr1_f),
    ('dbmts', var_3utr1, '10.12', int(md_utilities.external_tools['Eigen']['dbMTS_pred_col']), 'dbmts', var_3utr1_f),
    ('dbmts', var_3utr1, '0.511638467', int(md_utilities.external_tools['dbMTS']['miranda_rankscore_col']), 'dbmts', var_3utr1_f),
    ('dbmts', var_3utr1, '0.656990242', int(md_utilities.external_tools['dbMTS']['targetscan_rankscore_col']), 'dbmts', var_3utr1_f),
    ('dbmts', var_3utr2, '0.102982936', int(md_utilities.external_tools['dbMTS']['rnahybrid_rankscore_col']), 'dbmts', var_3utr2_f),
    ('CADD', var_3utr2, '0.05', int(md_utilities.external_tools['CADD']['raw_col']), 'cadd', var_3utr2_f),
    ('CADD', var_3utr2, '1.299', int(md_utilities.external_tools['CADD']['phred_col']), 'cadd', var_3utr2_f),
    ('CADD', var_dup, '1.799622', int(md_utilities.external_tools['CADD']['raw_col']), 'cadd_indels', var_dup_f),
    ('CADD', var_dup, '15.80', int(md_utilities.external_tools['CADD']['phred_col']), 'cadd_indels', var_dup_f),
    ('spliceAI', var, 'SpliceAI=A|USH2A|0.00|0.00|0.01|0.00|-20|12|-20|46', 7, 'spliceai_snvs', var_f),
    ('spliceAI', var_spliceai, 'SpliceAI=A|CDH23|0.00|0.00|0.82|0.95|3|-1|3|-1', 7, 'spliceai_snvs', var_spliceai_f),
    ('spliceAI', var_dup, 'SpliceAI=AG|GBE1|0.00|0.00|0.00|0.00|32|50|-5|-12', 7, 'spliceai_indels', var_dup_f),
    ('SpliceAI2', var_spliceai, '0.71', int(md_utilities.external_tools['SpliceAI2']['summary_score_col']), "{0}snv/chr{1}.filtered.tsv.bgz".format(md_utilities.local_files['spliceai2_folder']['abs_path'], var_spliceai['chr']), var_spliceai_f),
    ('SpliceAI2', var, 'No match in SpliceAI2', int(md_utilities.external_tools['SpliceAI2']['summary_score_col']), "{0}snv/chr{1}.filtered.tsv.bgz".format(md_utilities.local_files['spliceai2_folder']['abs_path'], var['chr']), var_f),
    ('SpliceAI2', var2, '0.02', int(md_utilities.external_tools['SpliceAI2']['summary_score_col']), "{0}snv/chr{1}.filtered.tsv.bgz".format(md_utilities.local_files['spliceai2_folder']['abs_path'], var2['chr']), var_f2),
    ('SpliceAI2', var_indel, 'No match in SpliceAI2', int(md_utilities.external_tools['SpliceAI2']['summary_score_col']), "{0}indel/chr{1}.filtered.tsv.bgz".format(md_utilities.local_files['spliceai2_folder']['abs_path'], var_indel['chr']), var_indel_f),
    ('SpliceAI2', var_indel2, 'No match in SpliceAI2', int(md_utilities.external_tools['SpliceAI2']['summary_score_col']), "{0}indel/chr{1}.filtered.tsv.bgz".format(md_utilities.local_files['spliceai2_folder']['abs_path'], var_indel2['chr']), var_indel2_f),
    ('SpliceAI2', var_5utr1, '0.02', int(md_utilities.external_tools['SpliceAI2']['summary_score_col']), "{0}snv/chr{1}.filtered.tsv.bgz".format(md_utilities.local_files['spliceai2_folder']['abs_path'], var_5utr1['chr']), var_5utr1_f),
    ('SpliceAI2', var_3utr1, 'No match in SpliceAI2', int(md_utilities.external_tools['SpliceAI2']['summary_score_col']), "{0}snv/chr{1}.filtered.tsv.bgz".format(md_utilities.local_files['spliceai2_folder']['abs_path'], var_3utr1['chr']), var_3utr1_f),
    ('SpliceAI2', var_3utr2, 'No match in SpliceAI2', int(md_utilities.external_tools['SpliceAI2']['summary_score_col']), "{0}snv/chr{1}.filtered.tsv.bgz".format(md_utilities.local_files['spliceai2_folder']['abs_path'], var_3utr2['chr']), var_3utr2_f),
    ('SpliceAI2', var_dup, '0.01', int(md_utilities.external_tools['SpliceAI2']['summary_score_col']), "{0}indel/chr{1}.filtered.tsv.bgz".format(md_utilities.local_files['spliceai2_folder']['abs_path'], var_dup['chr']), var_dup_f),
    ('SpliceAI2', var_ss, '0.7', int(md_utilities.external_tools['SpliceAI2']['summary_score_col']), "{0}snv/chr{1}.filtered.tsv.bgz".format(md_utilities.local_files['spliceai2_folder']['abs_path'], var_ss['chr']), var_ss_f),
    ('SpliceAI2', var_silent, 'No match in SpliceAI2', int(md_utilities.external_tools['SpliceAI2']['summary_score_col']), "{0}snv/chr{1}.filtered.tsv.bgz".format(md_utilities.local_files['spliceai2_folder']['abs_path'], var_silent['chr']), var_silent_f),
    ('gnomAD exome', var, '0.0010', 5, 'gnomad_exome_hg38', var_f),
    ('gnomAD exome', var, '0.0021', 20, 'gnomad_exome_hg38', var_f),
    ('gnomAD exome', var_dup, '1.0', 5, 'gnomad_exome_hg38', var_dup_f),
    ('gnomAD genome', var, '0.0010', 5, 'gnomad_genome_hg38', var_f),
    ('gnomAD genome', var_dup, '1.0', 5, 'gnomad_genome_hg38', var_dup_f),
    ('gnomADv4 genome', var, '0.0013', 5, 'gnomad_4_genome', var_f),
    ('gnomADv4 genome', var_dup, '1.0000', 5, 'gnomad_4_genome', var_dup_f),
    ('gnomADv4 exome', var, '0.0015', 5, 'gnomad_4_exome', var_f),
    ('gnomADv4 exome', var_dup, '1.0000', 5, 'gnomad_4_exome', var_dup_f),
    ('Mistic', var, '0.876', 4, 'mistic', var_f),
    ('NCBoost', var_5utr1, '0.1424310803413391', 8, 'ncboost', var_5utr1_f),
    ('dbscSNV', var_ss, '0.9999', 14, 'dbscsnv', var_ss_f),
    ('dbscSNV', var_ss, '0.928', 15, 'dbscsnv', var_ss_f),
    ('MorfeeDB', var_5utr1, 'uTIS', 10, 'morfeedb', var_5utr1_f),
    ('MorfeeDB', var_5utr1, 'not_overlapping; overlapping_0.32%', 12, 'morfeedb', var_5utr1_f),
    ('GPN-MSA', var_5utr1, '-4.60', 4,  'gpnmsa', var_5utr1_f),
    ('GPN-MSA', var_3utr1, '-1.64', 4,  'gpnmsa', var_3utr1_f),
    ('GPN-MSA', var_3utr2, '-1.50', 4,  'gpnmsa', var_3utr2_f),
    ('ReMM', var_5utr1, '0.902701', 2,  'remm', var_5utr1_f),
    ('ReMM', var_3utr1, '0.649029', 2,  'remm', var_3utr1_f),
    ('ReMM', var_3utr2, '0.804145', 2,  'remm', var_3utr2_f),
    ('MaveDB', var_indel2, '0.211525773117628', 16,  'mavedb', var_indel2_f),
    ('MaveDB', var_indel2, 'p.Cys93Leu', 15,  'mavedb', var_indel2_f),
    ('MaveDB', var_indel2, 'urn:mavedb:00000789-a-1', 6,  'mavedb', var_indel2_f),
    ('MaveDB', var_indel2, 'urn:mavedb:00000789-a-1#954', 12,  'mavedb', var_indel2_f),
    ('PromoterAI', var_prom1, '-0.0024', 9,  'promoterai', ''),
    ('MetaDome', var, '0.9000000000000001', 7,  'metadome', var_f),
    ('SynMall', var_silent, '0.3106537902425725', 8,  'synmall', var_silent_f)
))
def test_get_value_from_tabix_file(app, client, tool, var, expected, record_number, file_name, var_f):
    with app.app_context():
        g = fake_g_obj()
        db_pool, db = get_db()
        tabix_file = file_name if tool == 'SpliceAI2' else md_utilities.local_files[file_name]['abs_path']
        record = md_utilities.get_value_from_tabix_file(tool, tabix_file, var, var_f, db)
        print(record_number)
        print(tool)
        print(md_utilities.local_files[file_name]['abs_path']) if tool != "SpliceAI2" else print(tabix_file)
        print(record)
        db_pool.putconn(db)
        if tool == 'MorfeeDB':
            assert re.search(expected, record[0][record_number])
        else:
            assert expected == record if isinstance(record, str) else re.search(expected, record[record_number])
        # record = md_utilities.get_value_from_tabix_file('Clinvar', md_utilities.local_files['clinvar_hg38']['abs_path'], var)
        # assert re.search('Pathogenic', record[7])
        # assert re.search('2356', record[2])


@pytest.mark.parametrize(('tool', 'var', 'expected', 'file_name', 'var_f'), (
    ('phyloPPrimates', var_3utr1, '0.1080', 'phylop_primates_bw', var_3utr1_f),
    ('Cactus_241_way', var_3utr1, '-0.0820', 'cactus241way_bw', var_3utr1_f),
    ('phyloPPrimates', var, '0.9980', 'phylop_primates_bw', var_f),
    ('Cactus_241_way', var, '6.8870', 'cactus241way_bw', var_f),
    ('phyloPPrimates', var_5utr1, '0.4860', 'phylop_primates_bw', var_5utr1_f),
    ('Cactus_241_way', var_5utr1, '0.1710', 'cactus241way_bw', var_5utr1_f),
    ('phyloPPrimates', var_3utr2, '0.0209', 'phylop_primates_bw', var_3utr2_f),
    ('Cactus_241_way', var_3utr2, '0.3370', 'cactus241way_bw', var_3utr2_f)
    # ('phyloPPrimates exome', var_prom1, '', 'phylop_primates_bw', ''),
    # ('Cactus_241_way', var_prom1, '', 'cactus241way_bw', ''),
))
def test_get_bigwig_score(app, client, tool, var, expected, file_name, var_f):
    with app.app_context():
        g = fake_g_obj()
        db_pool, db = get_db()
        record = md_utilities.get_bigwig_score(tool, md_utilities.local_files[file_name]['abs_path'], var)
        print(tool)
        print(md_utilities.local_files[file_name]['abs_path'])
        print(record)
        db_pool.putconn(db)
        assert re.search(expected, str(record))


def test_getdbNSFP_results():
    # clinpred
    record = md_utilities.get_value_from_tabix_file('dbnsfp', md_utilities.local_files['dbnsfp']['abs_path'], var, var_f)
    score, pred, star = md_utilities.getdbNSFP_results(0, 117, 119, ';', 'basic', 1.1, 'gt', record)
    assert score == '0.883407413959503'
    assert pred == 'Damaging'
    assert star == ''


@pytest.mark.parametrize(('predictor', 'value', 'result_color'), (
    ('spliceai', 0.1270, '#00A020'),
    ('spliceai', 0.0000, '#00A020'),
    ('spliceai', 0.4289, '#FFA020'),
    ('spliceai', 0.6854, '#FF6020'),
    ('spliceai', 0.9847, '#FF0000'),
    ('absplice', 0.0012, '#00A020'),
    ('absplice', 0.0000, '#00A020'),
    ('absplice', 0.0123, '#FFA020'),
    ('absplice', 0.0678, '#FF6020'),
    ('absplice', 0.2678, '#FF0000'),
    ('spliceai2', 0.0000, '#00A020'),
    ('spliceai2', 0.0900, '#00A020'),
    ('spliceai2', 0.1000, '#FFA020'),
    ('spliceai2', 0.2400, '#FFA020'),
    ('spliceai2', 0.2500, '#FF6020'),
    ('spliceai2', 0.4900, '#FF6020'),
    ('spliceai2', 0.5000, '#FF0000'),
    ('spliceai2', 0.5100, '#FF0000')
))
def test_get_splice_predictor_color(predictor, value, result_color):
    color = md_utilities.get_splice_predictor_color(predictor, value)
    assert color == result_color


@pytest.mark.parametrize(('input_score', 'input_pred', 'threshold', 'direction', 'mode', 'output_score', 'output_pred', 'output_star'), (
    ('0.04;0.21', 'D;N', '0.05', 'lt', 'basic', '0.04', 'Damaging', '*'),
    ('0.96;0.21', 'D;B', '0.50', 'gt', 'pph2', '0.96', 'Probably Damaging', '*'),
    ('0.64;0.21', 'N;N', '0.05', 'lt', 'basic', '.', 'no prediction', '')
))
def test_get_most_other_deleterious_pred(
        input_score, input_pred, threshold, direction, mode,
        output_score, output_pred, output_star):
    score, pred, star = md_utilities.get_most_other_deleterious_pred(input_score, input_pred, threshold, direction, mode)
    assert score == output_score
    assert pred == output_pred
    assert star == output_star


@pytest.mark.parametrize(('value', 'result_color', 'predictor'), (
    (0.12, '#00A020', 'dbscsnv'),
    (0.85, '#FF0000', 'dbscsnv'),
    (0.12, '#00A020', 'phylop_primates'),
    (0.85, '#FF0000', 'phylop_primates'),
    (0.12, '#00A020', 'cactus241way'),
    (1.85, '#FF0000', 'cactus241way'),
    (0.12, '#00A020', 'promoterai'),
    (0.85, '#FF0000', 'promoterai')
))
def test_get_preditor_single_threshold_color(client, value, result_color, predictor):
    color = md_utilities.get_preditor_single_threshold_color(value, predictor)
    assert color == result_color


@pytest.mark.parametrize(('value', 'result_color', 'predictor'), (
    # (0, '#00A020', 'fathmm'),
    # (-5.88, '#FF0000', 'fathmm')
    (-5.88, '#00A020', 'gpnmsa'),
    (-7.88, '#FF0000', 'gpnmsa')
))
def test_get_preditor_double_threshold_color(client, value, result_color, predictor):
    color = md_utilities.get_preditor_single_threshold_reverted_color(value, predictor)
    assert color == result_color


@pytest.mark.parametrize(('value', 'result_color', 'predictor_min', 'predictor_max', 'mid_effect_color'), (
    (0.12, '#00A020', 'pph2_hdiv_mid', 'pph2_hdiv_max', ''),
    (0.97, '#FF0000', 'pph2_hdiv_mid', 'pph2_hdiv_max', ''),
    (0.1, '#00A020', 'revel_min', 'revel_max', ''),
    (0.3, '#000000', 'revel_min', 'revel_max', 'no_effect'),
    (0.6, '#FF0000', 'revel_min', 'revel_max', ''),
    (0.1, '#00A020', 'am_min', 'am_max', ''),
    (0.4, '#000000', 'am_min', 'am_max', 'no_effect'),
    (0.6, '#FF0000', 'am_min', 'am_max', ''),
    (0.97, '#FF0000', 'remm_lp', 'remm_p', ''),
    (0.94, '#FF6020', 'remm_lp', 'remm_p', ''),
    (0.91, '#00A020', 'remm_lp', 'remm_p', '')
))
def test_get_preditor_double_threshold_color(client, value, result_color, predictor_min, predictor_max, mid_effect_color):
    if mid_effect_color != '':
        color = md_utilities.get_preditor_double_threshold_color(value, predictor_min, predictor_max, mid_effect_color)
    else:
        color = md_utilities.get_preditor_double_threshold_color(value, predictor_min, predictor_max)
    assert color == result_color


@pytest.mark.parametrize(('value', 'result_color', 'predictor_min', 'predictor_max', 'mid_effect_color'), (
    (-4.8, '#FF6020', 'popeve_mid', 'popeve_max', ''),
    (-6, '#FF0000', 'popeve_mid', 'popeve_max', ''),
    (-3, '#00A020', 'popeve_mid', 'popeve_max', '')
))
def test_get_preditor_double_threshold_reverted_color(client, value, result_color, predictor_min, predictor_max, mid_effect_color):
    if mid_effect_color != '':
        color = md_utilities.get_preditor_double_threshold_reverted_color(value, predictor_min, predictor_max, mid_effect_color)
    else:
        color = md_utilities.get_preditor_double_threshold_reverted_color(value, predictor_min, predictor_max)
    assert color == result_color


@pytest.mark.parametrize(('val', 'result'), (
    ('0.1', ['highly intolerant', '#D7191C']),
    ('0.2', ['intolerant', '#FF0000']),
    ('0.6', ['slightly intolerant', '#FF6020']),
    ('0.8', ['neutral', '#F9D057']),
    ('0.95', ['slightly tolerant', '#00CCBC']),
    ('1.25', ['tolerant', '#2E64FE']),
    ('1.4', ['highly tolerant', '#0404B4'])
))
def test_get_metadome_colors(val, result):
    res = md_utilities.get_metadome_colors(val)
    assert res == result


@pytest.mark.parametrize(('val', 'result'), (
    ('0.1', 'Benign'),
    ('0.2', 'Uncertain'),
    ('0.6', 'Damaging'),
    ('0.8', 'Damaging'),
    ('.', 'no prediction'),
    (None, 'no prediction'),
))
def test_build_revel_pred(val, result):
    res = md_utilities.build_revel_pred(val)
    assert res == result


@pytest.mark.parametrize(('g_name', 'pos_end'), (
    ('216422237G>A', '216422237'),
    ('76885812_76885817del', '76885817'),
    ('76885812_76885813insATGC', '76885813'),
    ('76885812_76885817dup', '76885817')
))
def test_compute_pos_end(g_name, pos_end):
    pos = md_utilities.compute_pos_end(g_name)
    assert pos == pos_end


@pytest.mark.parametrize(('vv_expr', 'result'), (
    ('8i', 'intron'),
    ('72', 'exon'),
    ('xc', 'segment_type_error'),
))
def test_get_segment_type_from_vv(vv_expr, result):
    segment_type = md_utilities.get_segment_type_from_vv(vv_expr)
    assert segment_type == result


@pytest.mark.parametrize(('vv_expr', 'result'), (
    ('8i', '8'),
    ('72', '72'),
    ('xc', 'segment_number_error'),
))
def test_get_segment_number_from_vv(vv_expr, result):
    segment_number = md_utilities.get_segment_number_from_vv(vv_expr)
    assert segment_number == result


@pytest.mark.parametrize(('start', 'end', 'result'), (
    (39911401, 39911412, '12'),
    (39927059, 39928306, '1248'),
    (39928306, 39927059, 'segment_size_error'),
    (39928306, '39927059', 'segment_size_error'),
    ('dzzfe', 39927059, 'segment_size_error'),
    (3992705, '39928306p', 'segment_size_error')
))
def test_get_segment_size_from_vv(start, end, result):
    segment_size = md_utilities.get_segment_size_from_vv(start, end)
    assert segment_size == result


# deprecated see https://github.com/beboche/MobiDetails/issues/45
# @pytest.mark.parametrize(('cigar', 'result'), (
#     ('8=', '8'),
#     ('72258=', '72258'),
#     ('xc', 'cigar_error'),
# ))
# def test_get_segment_size_from_vv_cigar(cigar, result):
#     segment_size = md_utilities.get_segment_size_from_vv_cigar(cigar)
#     assert segment_size == result


@pytest.mark.parametrize(('gene_symbol', 'transcript', 'ncbi_chr', 'exon_number', 'start_result'), (
    ('A2ML1', 'NM_144670.6', 'NC_000012.12', '27', '8860881'),
    ('A2ML1', 'NM_144670.6', 'NC_000012.13', '27', 'transcript_error'),
    ('A2ML1', 'NM_001282424.3', 'NC_000012.12', '27', 'transcript_error'),
    ('ABCA4', 'NM_000350.3', 'NC_000001.11', '22', '94042898'),
    ('ABCA4', 'NM_000350.3', 'NC_000001.11', '82', 'transcript_error'),
    ('ABCA4', 'NM_000350.7', 'NC_000001.11', '22', 'transcript_error'),
))
def test_get_positions_dict_from_vv_json(gene_symbol, transcript, ncbi_chr, exon_number, start_result):
    positions = md_utilities.get_positions_dict_from_vv_json(gene_symbol, transcript, ncbi_chr, exon_number)
    if isinstance(positions, str):
        assert positions == start_result
    else:
        assert positions['segment_start'] == start_result


@pytest.mark.parametrize(('gene_symbol', 'transcript', 'ncbi_chr', 'strand', 'start_result', 'end_result'), (
    ('A2ML1', 'NM_144670.6', 'NC_000012.12', '+', 8822621, 8876787),
    ('A2ML1', 'NM_144670.6', 'NC_000012.12', '-', -2, -2),
    ('A2ML1', 'NM_144670.1', 'NC_000012.12', '+', -1, -1),
    ('GJB2', 'NM_004004.6', 'NC_000013.11', '-', 20187470, 20192938),
    ('GJB2', 'NM_004004.6', 'NC_000013.11', '+', -2, -2),
    ('GJB2', 'NM_004004.1', 'NC_000013.11', '-', -1, -1),
))
def test_get_genomic_transcript_positions_from_vv_json(app, gene_symbol, transcript, ncbi_chr, strand, start_result, end_result):
    with app.test_request_context('/'):
        start, end = md_utilities.get_genomic_transcript_positions_from_vv_json(gene_symbol, transcript, ncbi_chr, strand)
        print('start: {0}, end: {1}'.format(start, end))
        assert start == start_result and end == end_result

vv_dict = {
  "flag": "gene_variant",
  "NM_206933.4:c.100_101delinsA": {
    "hgvs_lrg_transcript_variant": "",
    "validation_warnings": [],
    "refseqgene_context_intronic_sequence": "",
    "alt_genomic_loci": [],
    "transcript_description": "Homo sapiens usherin (USH2A), transcript variant 2, mRNA",
    "gene_symbol": "USH2A",
    "hgvs_predicted_protein_consequence": {
      "tlr": "NP_996816.2:p.(Arg34LysfsTer111)",
      "slr": "NP_996816.2:p.(R34Kfs*111)"
    },
    "submitted_variant": "NM_206933.4:c.100_101delCGinsA",
    "genome_context_intronic_sequence": "",
    "hgvs_lrg_variant": "",
    "hgvs_transcript_variant": "NM_206933.4:c.100_101delinsA",
    "hgvs_refseqgene_variant": "NG_009497.1:g.6160_6161delinsA",
    "primary_assembly_loci": {
      "hg19": {
        "hgvs_genomic_description": "NC_000001.10:g.216595578_216595579delinsT",
        "vcf": {
          "chr": "chr1",
          "ref": "CG",
          "pos": "216595578",
          "alt": "T"
        }
      },
      "hg38": {
        "hgvs_genomic_description": "NC_000001.11:g.216422236_216422237delinsT",
        "vcf": {
          "chr": "chr1",
          "ref": "CG",
          "pos": "216422236",
          "alt": "T"
        }
      },
      "grch37": {
        "hgvs_genomic_description": "NC_000001.10:g.216595578_216595579delinsT",
        "vcf": {
          "chr": "1",
          "ref": "CG",
          "pos": "216595578",
          "alt": "T"
        }
      },
      "grch38": {
        "hgvs_genomic_description": "NC_000001.11:g.216422236_216422237delinsT",
        "vcf": {
          "chr": "1",
          "ref": "CG",
          "pos": "216422236",
          "alt": "T"
        }
      }
    },
    "reference_sequence_records": {
      "refseqgene": "https://www.ncbi.nlm.nih.gov/nuccore/NG_009497.1",
      "protein": "https://www.ncbi.nlm.nih.gov/nuccore/NP_996816.2",
      "transcript": "https://www.ncbi.nlm.nih.gov/nuccore/NM_206933.4"
    },
    "variant_exonic_positions": {
      "NC_000001.10": {
        "end_exon": "2",
        "start_exon": "2"
      },
      "NC_000001.11": {
        "end_exon": "2",
        "start_exon": "2"
      },
      "NG_009497.2": {
        "end_exon": "2",
        "start_exon": "2"
      }
    }
  },
  "metadata": {
    "variantvalidator_hgvs_version": "1.1.3",
    "uta_schema": "uta_20180821",
    "seqrepo_db": "2018-08-21",
    "variantvalidator_version": "v0.2.5"
  }
}
hg38_test_d = {
    'genome_version': 'hg38',
    'g_name': '216422236_216422237delinsT',
    'chr': '1',
    'pos_ref': 'CG',
    'pos': '216422236',
    'pos_alt': 'T'
}
hg19_test_d = {
    'genome_version': 'hg19',
    'g_name': '216595578_216595579delinsT',
    'chr': '1',
    'pos_ref': 'CG',
    'pos': '216595578',
    'pos_alt': 'T'
}


@pytest.mark.parametrize(('genome', 'var', 'test_d', 'vv_dict'), (
    ('hg38', 'NM_206933.4:c.100_101delinsA', hg38_test_d, vv_dict),
    ('hg19', 'NM_206933.4:c.100_101delinsA', hg19_test_d, vv_dict)
))
def test_get_genomic_values(genome, var, test_d, vv_dict):
    var_dict = md_utilities.get_genomic_values(genome, vv_dict, var)
    assert var_dict == test_d


@pytest.mark.parametrize(('vv_dict'), (
    (vv_dict),
))
def test_check_vv_variant_data(vv_dict):
    verif_data = md_utilities.check_vv_variant_data('NM_206933.4:c.100_101delinsA', vv_dict)
    print(verif_data)
    assert verif_data is True


vv_warning1 = {'flag': 'warning', 'metadata': {'variantvalidator_hgvs_version': '2.0.1', 'variantvalidator_version': '2.0.1.dev16+g3ea810a', 'vvdb_version': 'vvdb_2021_4', 'vvseqrepo_db': 'VV_SR_2021_2/master', 'vvta_version': 'vvta_2021_2'}, 'validation_warning_1': {'alt_genomic_loci': [], 'annotations': {}, 'gene_ids': {}, 'gene_symbol': '', 'genome_context_intronic_sequence': '', 'hgvs_lrg_transcript_variant': '', 'hgvs_lrg_variant': '', 'hgvs_predicted_protein_consequence': {'lrg_slr': '', 'lrg_tlr': '', 'slr': '', 'tlr': ''}, 'hgvs_refseqgene_variant': '', 'hgvs_transcript_variant': '', 'primary_assembly_loci': {}, 'reference_sequence_records': '', 'refseqgene_context_intronic_sequence': '', 'selected_assembly': 'GRCh38', 'submitted_variant': 'NM_000059.3:c.68-7_68-8delinsAA', 'transcript_description': '', 'validation_warnings': [
    "base start position must be <= end position: Did you mean NM_000059.3:c.68-8_68-7delinsAA?",
    "LovdSyntaxcheckWarning: This variant description contains positions not given in the correct order.",
    "LovdSyntaxcheckError: To verify intronic positions, add a genomic context to the transcript reference sequence.",
    "LovdSyntaxcheckSuggestions: [NM_000059.3:c.68-8_68-7delinsAA, 0.09]",
    "LovdSyntaxcheckSource: https://api.lovd.nl/v2/checkHGVS/NM_000059.3:c.68-7_68-8delinsAA",
    "LovdSyntaxcheckLibraryVersion: 0.6.0"
], 'variant_exonic_positions': None}}

vv_warning2 = {'flag': 'warning', 'metadata': {'variantvalidator_hgvs_version': '2.0.1', 'variantvalidator_version': '2.0.1.dev16+g3ea810a', 'vvdb_version': 'vvdb_2021_4', 'vvseqrepo_db': 'VV_SR_2021_2/master', 'vvta_version': 'vvta_2021_2'}, 'validation_warning_1': {'alt_genomic_loci': [], 'annotations': {}, 'gene_ids': {}, 'gene_symbol': '', 'genome_context_intronic_sequence': '', 'hgvs_lrg_transcript_variant': '', 'hgvs_lrg_variant': '', 'hgvs_predicted_protein_consequence': {'lrg_slr': '', 'lrg_tlr': '', 'slr': '', 'tlr': ''}, 'hgvs_refseqgene_variant': '', 'hgvs_transcript_variant': '', 'primary_assembly_loci': {}, 'reference_sequence_records': '', 'refseqgene_context_intronic_sequence': '', 'selected_assembly': 'GRCh38', 'submitted_variant': 'NM_001292063.2:c.71_78delAGTCCCTG*', 'transcript_description': '', 'validation_warnings': ['Removing redundant reference bases from variant description', 'NM_001292063.2:c.71_78del*: char 34: expected EOF'], 'variant_exonic_positions': None}}

vv_warning3 = {'flag': 'warning', 'metadata': {'variantvalidator_hgvs_version': '2.0.1', 'variantvalidator_version': '2.0.1.dev16+g3ea810a', 'vvdb_version': 'vvdb_2021_4', 'vvseqrepo_db': 'VV_SR_2021_2/master', 'vvta_version': 'vvta_2021_2'}, 'validation_warning_1': {'alt_genomic_loci': [], 'annotations': {}, 'gene_ids': {}, 'gene_symbol': '', 'genome_context_intronic_sequence': '', 'hgvs_lrg_transcript_variant': '', 'hgvs_lrg_variant': '', 'hgvs_predicted_protein_consequence': {'lrg_slr': '', 'lrg_tlr': '', 'slr': '', 'tlr': ''}, 'hgvs_refseqgene_variant': '', 'hgvs_transcript_variant': '', 'primary_assembly_loci': {}, 'reference_sequence_records': '', 'refseqgene_context_intronic_sequence': '', 'selected_assembly': 'GRCh38', 'submitted_variant': 'NM_021175.4:c.*203G>T', 'transcript_description': '', 'validation_warnings': ['Using a transcript reference sequence to specify a variant position that lies outside of the reference sequence is not HGVS-compliant: Instead re-submit NC_000019.10:g.35285245G>T'], 'variant_exonic_positions': None}}

vv_warning4 = {'flag': 'warning', 'metadata': {'variantvalidator_hgvs_version': '2.0.1', 'variantvalidator_version': '2.0.1.dev50+g4572981', 'vvdb_version': 'vvdb_2021_4', 'vvseqrepo_db': 'VV_SR_2021_2/master', 'vvta_version': 'vvta_2021_2'}, 'validation_warning_1': {'alt_genomic_loci': [], 'annotations': {}, 'gene_ids': {}, 'gene_symbol': '', 'genome_context_intronic_sequence': '', 'hgvs_lrg_transcript_variant': '', 'hgvs_lrg_variant': '', 'hgvs_predicted_protein_consequence': {'lrg_slr': '', 'lrg_tlr': '', 'slr': '', 'tlr': ''}, 'hgvs_refseqgene_variant': '', 'hgvs_transcript_variant': '', 'primary_assembly_loci': {}, 'reference_sequence_records': '', 'refseqgene_context_intronic_sequence': '', 'selected_assembly': 'GRCh38', 'submitted_variant': 'NM_058216.3:c.1026+5_1026+7de', 'transcript_description': '', 'validation_warnings': [
    "HgvsSyntaxError: 1026+5_1026+7de: char 14: expected one of =, or >",
    "LovdSyntaxcheckWarning: We stopped reading past NM_058216.3. We could not interpret :c.1026+5_1026+7de.",
    "LovdSyntaxcheckError: This input requires a variant description; reference sequence given.",
    "LovdSyntaxcheckSuggestions: [NM_058216.3, 1]",
    "LovdSyntaxcheckSource: https://api.lovd.nl/v2/checkHGVS/NM_058216.3:c.1026+5_1026+7de",
    "LovdSyntaxcheckLibraryVersion: 0.6.0"
], 'variant_exonic_positions': None}}

vv_warning5 = {'flag': 'warning', 'metadata': {'variantvalidator_hgvs_version': '2.0.1', 'variantvalidator_version': '2.0.1.dev50+g4572981', 'vvdb_version': 'vvdb_2021_4', 'vvseqrepo_db': 'VV_SR_2021_2/master', 'vvta_version': 'vvta_2021_2'}, 'validation_warning_1': {'alt_genomic_loci': [], 'annotations': {}, 'gene_ids': {}, 'gene_symbol': '', 'genome_context_intronic_sequence': '', 'hgvs_lrg_transcript_variant': '', 'hgvs_lrg_variant': '', 'hgvs_predicted_protein_consequence': {'lrg_slr': '', 'lrg_tlr': '', 'slr': '', 'tlr': ''}, 'hgvs_refseqgene_variant': '', 'hgvs_transcript_variant': '', 'primary_assembly_loci': {}, 'reference_sequence_records': '', 'refseqgene_context_intronic_sequence': '', 'selected_assembly': 'GRCh38', 'submitted_variant': 'NM_058216.3:c.1026+5_1026+7d', 'transcript_description': '', 'validation_warnings': [
    "HgvsSyntaxError: 1026+5_1026+7d: char 15: end of input",
    "LovdSyntaxcheckWarning: We stopped reading past NM_058216.3. We could not interpret :c.1026+5_1026+7d.",
    "LovdSyntaxcheckError: This input requires a variant description; reference sequence given.",
    "LovdSyntaxcheckSuggestions: [NM_058216.3, 1]",
    "LovdSyntaxcheckSource: https://api.lovd.nl/v2/checkHGVS/NM_058216.3:c.1026+5_1026+7d",
    "LovdSyntaxcheckLibraryVersion: 0.6.0"
], 'variant_exonic_positions': None}}

vv_warning6 = {'flag': 'warning', 'metadata': {'variantvalidator_hgvs_version': '2.0.1', 'variantvalidator_version': '2.0.1.dev50+g4572981', 'vvdb_version': 'vvdb_2021_4', 'vvseqrepo_db': 'VV_SR_2021_2/master', 'vvta_version': 'vvta_2021_2'}, 'validation_warning_1': {'alt_genomic_loci': [], 'annotations': {}, 'gene_ids': {}, 'gene_symbol': '', 'genome_context_intronic_sequence': '', 'hgvs_lrg_transcript_variant': '', 'hgvs_lrg_variant': '', 'hgvs_predicted_protein_consequence': {'lrg_slr': '', 'lrg_tlr': '', 'slr': '', 'tlr': ''}, 'hgvs_refseqgene_variant': '', 'hgvs_transcript_variant': '', 'primary_assembly_loci': {}, 'reference_sequence_records': '', 'refseqgene_context_intronic_sequence': '', 'selected_assembly': 'GRCh38', 'submitted_variant': 'NM_000179.3:c.4002-10_4002-9ins22', 'transcript_description': '', 'validation_warnings': [
    "The length of the variant is not formatted following the HGVS guidelines. Please rewrite e.g. 10 to N[10](where N is an unknown nucleotide)",
    "LovdSyntaxcheckWarning: The part after ins does not follow HGVS guidelines.",
    "LovdSyntaxcheckError: To verify intronic positions, add a genomic context to the transcript reference sequence.",
    "LovdSyntaxcheckSuggestions: [NM_000179.3:c.4002-10_4002-9insN[22], 0.1]",
    "LovdSyntaxcheckSource: https://api.lovd.nl/v2/checkHGVS/NM_000179.3:c.4002-10_4002-9ins22",
    "LovdSyntaxcheckLibraryVersion: 0.6.0"
], 'variant_exonic_positions': None}}


@pytest.mark.parametrize(('vv_data', 'return_warning'), (
    (vv_warning1, 'base start position must be <= end position: Did you mean NM_000059.3:c.68-8_68-7delinsAA?'),
    (vv_warning2, 'Removing redundant reference bases from variant description'),
    (vv_warning3, 'Using a transcript reference sequence to specify a variant position that lies outside of the reference sequence is not HGVS-compliant'),
    (vv_warning4, r'We stopped reading past NM_058216\.3\. We could not interpret :c\.1026\+5_1026\+7de'),
    (vv_warning5, r'We stopped reading past NM_058216\.3\. We could not interpret :c\.1026\+5_1026\+7d'),
    (vv_warning6, 'The part after ins does not follow HGVS guidelines'),
    (vv_dict, ''),
))
def test_return_vv_validation_warnings(vv_data, return_warning):
    # assert md_utilities.return_vv_validation_warnings(vv_data) == return_warning
    print(return_warning)
    print(md_utilities.return_vv_validation_warnings(vv_data))
    assert re.search(return_warning, md_utilities.return_vv_validation_warnings(vv_data))


@pytest.mark.parametrize(('vv_api_hello_url', 'vv_api_url'), (
    ('https://www181.lamp.le.ac.uk/hello/?content-type=application/json', 'https://www181.lamp.le.ac.uk/'),
    ('http://restvv1.chu-montpellier.fr/hello/?content-type=application/json', 'http://restvv1.chu-montpellier.fr/'),
    # ('http://rvv.chu-montpellier.fr/hello/?content-type=application/json', 'http://rvv.chu-montpellier.fr/'),
    ('http://restvv2.chu-montpellier.fr/hello/?content-type=application/json', 'http://restvv2.chu-montpellier.fr/'),
    ('https://github.com', None),
    ('abcgcece', None),
))
def test_test_vv_api_url(app, vv_api_hello_url, vv_api_url):
    with app.test_request_context(headers={'user-agent': 'MobiDetails test'}):
        assert  md_utilities.test_vv_api_url(vv_api_hello_url, vv_api_url) == vv_api_url


@pytest.mark.parametrize(('caller', 'vv_api_url'), (
    ('browser', 'http://restvv1.chu-montpellier.fr/'),
    ('cli', 'http://restvv2.chu-montpellier.fr/'),
    ('nothing', 'http://restvv2.chu-montpellier.fr/'),
    (None, 'http://restvv1.chu-montpellier.fr/'),
))
def test_get_vv_api_url(app, caller, vv_api_url):
    with app.test_request_context(headers={'user-agent': 'MobiDetails test'}):
        if caller:
            api_url = md_utilities.get_vv_api_url(caller)
            assert 'http' in api_url
            assert api_url == vv_api_url
        else:
            api_url = md_utilities.get_vv_api_url()
            assert 'http' in api_url
            assert api_url == vv_api_url


class fake_g_obj:
    user = dict(username='mobidetails', id=1)


def test_vv_internal_server_error():
    vv_error = {'message': 'Internal Server Error'}
    assert 'mobidetails_error' in md_utilities.vv_internal_server_error('cli', vv_error, 'NM_001322246.2:c.2del')


vv_intergenic_dict = {'flag': 'intergenic', 'intergenic_variant_1': {'alt_genomic_loci': [], 'annotations': {}, 'gene_ids': {'ccds_ids': [], 'ensembl_gene_id': 'ENSG00000039068', 'entrez_gene_id': '999', 'hgnc_id': 'HGNC:1748', 'omim_id': ['192090'], 'ucsc_id': 'uc002ewg.2'}, 'gene_symbol': 'CDH1', 'genome_context_intronic_sequence': '', 'hgvs_lrg_transcript_variant': '', 'hgvs_lrg_variant': 'LRG_301:g.4923G>A', 'hgvs_predicted_protein_consequence': {'lrg_slr': '', 'lrg_tlr': '', 'slr': '', 'tlr': ''}, 'hgvs_refseqgene_variant': 'NG_008021.1:g.4923G>A', 'hgvs_transcript_variant': '', 'lovd_corrections': None, 'lovd_messages': None,
 'primary_assembly_loci': {'grch37': {'hgvs_genomic_description': 'NC_000016.9:g.68771117G>A', 'vcf': {'alt': 'A', 'chr': '16', 'pos': '68771117', 'ref': 'G'}}, 'grch38': {'hgvs_genomic_description': 'NC_000016.10:g.68737214G>A', 'vcf': {'alt': 'A', 'chr': '16', 'pos': '68737214', 'ref': 'G'}}, 'hg19': {'hgvs_genomic_description': 'NC_000016.9:g.68771117G>A', 'vcf': {'alt': 'A', 'chr': 'chr16', 'pos': '68771117', 'ref': 'G'}}, 'hg38': {'hgvs_genomic_description': 'NC_000016.10:g.68737214G>A', 'vcf': {'alt': 'A', 'chr': 'chr16', 'pos': '68737214', 'ref': 'G'}}}, 'reference_sequence_records': {'lrg': 'http://ftp.ebi.ac.uk/pub/databases/lrgex/LRG_301.xml', 'refseqgene': 'https://www.ncbi.nlm.nih.gov/nuccore/NG_008021.1'}, 'refseqgene_context_intronic_sequence': '', 'rna_variant_descriptions': None, 'selected_assembly': 'GRCh38', 'submitted_variant': '16:68737214:G:A', 'transcript_description': '', 'validation_warnings': ['No transcripts found that fully overlap the described variation in the genomic sequence'], 'variant_exonic_positions': None}, 'metadata': {'variantvalidator_hgvs_version': '2.2.1.dev7+g59392c5', 'variantvalidator_version': '3.0.2.dev98+g89a7f1c', 'vvdb_version': 'vvdb_2025_3', 'vvseqrepo_db': 'VV_SR_2025_02/master', 'vvta_version': 'vvta_2025_02'}}

# hg38_intergenic_test_d = {
#     'genome_version': 'hg38',
#     'g_name': '68737214G>A',
#     'chr': '16',
#     'pos_ref': 'G',
#     'pos': '216422236',
#     'pos_alt': 'A'
# }
# hg19_intergenic_test_d = {
#     'genome_version': 'hg19',
#     'g_name': '68771117G>A',
#     'chr': '16',
#     'pos_ref': 'G',
#     'pos': '216595578',
#     'pos_alt': 'A'
# }

def test_create_var_vv(client, app):
    with app.app_context():
        g = fake_g_obj()
        db_pool, db = get_db()
        res_id = md_utilities.create_var_vv(
            'NM_206933.4:c.100_101delinsA', 'USH2A', 'NM_206933.4',
            'c.100_101delinsA', 'c.100_101delinsA', vv_dict,
            'test', db, g
        )
        db_pool.putconn(db)
        print(res_id)
        assert isinstance(res_id, int)
        assert res_id == 955514


def test_create_var_vv_vcf_str(client, app):
    with app.app_context():
        g = fake_g_obj()
        db_pool, db = get_db()
        res_id_1 = md_utilities.create_var_vv_vcf_str(
            'intergenic_variant_1', None, None,
            'c.None', None, vv_intergenic_dict,
            'test', db, g
        )
        res_id_2 = md_utilities.create_var_vv_vcf_str(
            'NM_206933.4:c.100_101delinsA', 'USH2A', 'NM_206933.4',
            'c.100_101delinsA', 'c.100_101delinsA', vv_dict,
            'test', db, g
        )
        db_pool.putconn(db)
        print(res_id_1)
        print(res_id_2)
        assert isinstance(res_id_1, int)
        assert res_id_1 == 955690
        assert isinstance(res_id_2, int)
        assert res_id_2 == 955514
     

@pytest.mark.parametrize(('name', 'result'), (
    ('216595578_216595582delinsT', ('216595578', '216595582')),
    ('100_101del', ('100', '101')),
    ('100C>T', ('100', '100')),
))
def test_compute_start_end_pos(name, result):
    positions = md_utilities.compute_start_end_pos(name)
    assert positions == result


@pytest.mark.parametrize(('url', 'result'), (
    ('https://stackoverflow.com/questions/18423853/how-to-validate-url-and-redirect-to-some-url-using-flask', True),
    ('abcgeerg', False),
    ('http://194.167.35.195:8000/', True),
    ('https://rest.variantvalidator.org/', True)
))
def test_validate_url(url, result):
    assert md_utilities.validate_url(url) == result



@pytest.mark.parametrize(('url', 'result', 'index'), (
    ('https://stackoverflow.com/questions/18423853/how-to-validate-url-and-redirect-to-some-url-using-flask', 'https', 0),
    ('https://stackoverflow.com/questions/18423853/how-to-validate-url-and-redirect-to-some-url-using-flask', 'stackoverflow.com', 1),
    ('https://stackoverflow.com/questions/18423853/how-to-validate-url-and-redirect-to-some-url-using-flask', '/questions/18423853/how-to-validate-url-and-redirect-to-some-url-using-flask', 2),
    ('abcgeerg', '', 0),
    ('http://194.167.35.195:8000/', 'http', 0),
    ('https://rest.variantvalidator.org/', 'rest.variantvalidator.org', 1),
    ('/favourite', '', 0)
))
def test_parse_url(url, result, index):
    results = md_utilities.parse_url(url)
    print(results)
    if results:
        assert results[index] == result


@pytest.mark.parametrize(('seq', 'result'), (
    ('ATCG', 'CGAT'),
    ('TCTCCAGCCTTGGGAAAAGACCTCGTGACTCAGTCAAGGATATTGAAGCA',
        'TGCTTCAATATCCTTGACTGAGTCACGAGGTCTTTTCCCAAGGCTGGAGA'),
    ('TGCTTCAATATCCTTGACTGAGTCACGAGGTCTTTTCCCAAGGCTGGAGAA',
        'TTCTCCAGCCTTGGGAAAAGACCTCGTGACTCAGTCAAGGATATTGAAGCA')
))
def test_reverse_complement(seq, result):
    rev_comp = md_utilities.reverse_complement(seq)
    assert rev_comp == result


def test_prepare_email_html(app):
    with app.test_request_context('/variant/8'):
        # the prepare_email_html functions uses request object to send back the calling URL
        # then we use test_request_context
        # https://flask.palletsprojects.com/en/1.1.x/api/#flask.Flask.test_request_context
        email = md_utilities.prepare_email_html('Test', 'Test message')
        assert 'MobiDetails' in email


@pytest.mark.parametrize(('w', 'y', 'seq', 'scan_type', 'result'), (
    (9, 1, 'CTCCATGGCTCAGTGAACAAATTCT G CAATCCTCACTCTGGGCAGTGTGAG', 5, 'ACAAATTCT\t-30.52\nCAAATTCTG\t-17.88\nAAATTCTGC\t-13.03\nAATTCTGCA\t-35.61\nATTCTGCAA\t-22.21\nTTCTGCAAT\t-31.16\nTCTGCAATC\t-13.69\nCTGCAATCC\t-14.15\nTGCAATCCT\t-37.49\nGCAATCCTC\t-30.00\nCAATCCTCA\t-30.18\nAATCCTCAC\t-32.17\nATCCTCACT\t-15.42\nTCCTCACTC\t-21.75\nCCTCACTCT\t-29.76\nCTCACTCTG\t-35.21\nTCACTCTGG\t-20.42\nCACTCTGGG\t-24.21\nACTCTGGGC\t-9.48\nCTCTGGGCA\t-30.09\nTCTGGGCAG\t-20.17\nCTGGGCAGT\t-1.04\nTGGGCAGTG\t-8.17\nGGGCAGTGT\t-13.32\nGGCAGTGTG\t-43.55\nGCAGTGTGA\t-4.46\nCAGTGTGAG\t-14.47\n'),
    (9, 1, 'CTCCATGGCTCAGTGAACAAATTCT T CAATCCTCACTCTGGGCAGTGTGAG', 5, 'ACAAATTCT\t-30.52\nCAAATTCTT\t-14.12\nAAATTCTTC\t-21.88\nAATTCTTCA\t-33.58\nATTCTTCAA\t-31.95\nTTCTTCAAT\t-23.51\nTCTTCAATC\t-22.20\nCTTCAATCC\t-20.78\nTTCAATCCT\t-36.10\nTCAATCCTC\t-30.17\nCAATCCTCA\t-30.18\nAATCCTCAC\t-32.17\nATCCTCACT\t-15.42\nTCCTCACTC\t-21.75\nCCTCACTCT\t-29.76\nCTCACTCTG\t-35.21\nTCACTCTGG\t-20.42\nCACTCTGGG\t-24.21\nACTCTGGGC\t-9.48\nCTCTGGGCA\t-30.09\nTCTGGGCAG\t-20.17\nCTGGGCAGT\t-1.04\nTGGGCAGTG\t-8.17\nGGGCAGTGT\t-13.32\nGGCAGTGTG\t-43.55\nGCAGTGTGA\t-4.46\nCAGTGTGAG\t-14.47\n'),
    (9, 1, 'ACCTGAGCAACAAGGTGTAATGTAA G TAGTAGTGTAGGTATAAGCTTTCAT', 5, 'GTAATGTAA\t-26.02\nTAATGTAAG\t-27.41\nAATGTAAGT\t8.62\nATGTAAGTA\t-16.13\nTGTAAGTAG\t-32.34\nGTAAGTAGT\t-16.26\nTAAGTAGTA\t-7.04\nAAGTAGTAG\t-14.67\nAGTAGTAGT\t-20.80\nGTAGTAGTG\t-12.46\nTAGTAGTGT\t-12.39\nAGTAGTGTA\t-44.19\nGTAGTGTAG\t-16.49\nTAGTGTAGG\t-13.00\nAGTGTAGGT\t3.31\nGTGTAGGTA\t-24.84\nTGTAGGTAT\t-28.47\nGTAGGTATA\t-25.17\nTAGGTATAA\t4.04\nAGGTATAAG\t-20.14\nGGTATAAGC\t-3.70\nGTATAAGCT\t-24.17\nTATAAGCTT\t-24.77\nATAAGCTTT\t-32.94\nTAAGCTTTC\t-23.00\nAAGCTTTCA\t-10.32\nAGCTTTCAT\t-27.65\n'),
    (23, 1, 'ACCTGAGCAACAAGGTGTAATGTAA G TAGTAGTGTAGGTATAAGCTTTCAT', 3, 'CTGAGCAACAAGGTGTAATGTAA\t-20.92\nTGAGCAACAAGGTGTAATGTAAG\t-25.00\nGAGCAACAAGGTGTAATGTAAGT\t-42.43\nAGCAACAAGGTGTAATGTAAGTA\t-11.63\nGCAACAAGGTGTAATGTAAGTAG\t-10.20\nCAACAAGGTGTAATGTAAGTAGT\t-20.90\nAACAAGGTGTAATGTAAGTAGTA\t-30.33\nACAAGGTGTAATGTAAGTAGTAG\t-5.05\nCAAGGTGTAATGTAAGTAGTAGT\t-24.94\nAAGGTGTAATGTAAGTAGTAGTG\t-27.48\nAGGTGTAATGTAAGTAGTAGTGT\t-8.95\nGGTGTAATGTAAGTAGTAGTGTA\t-28.25\nGTGTAATGTAAGTAGTAGTGTAG\t-27.80\nTGTAATGTAAGTAGTAGTGTAGG\t-30.32\nGTAATGTAAGTAGTAGTGTAGGT\t-46.22\nTAATGTAAGTAGTAGTGTAGGTA\t-11.50\nAATGTAAGTAGTAGTGTAGGTAT\t-26.40\nATGTAAGTAGTAGTGTAGGTATA\t-37.78\nTGTAAGTAGTAGTGTAGGTATAA\t-48.82\nGTAAGTAGTAGTGTAGGTATAAG\t-25.70\nTAAGTAGTAGTGTAGGTATAAGC\t-32.61\nAAGTAGTAGTGTAGGTATAAGCT\t-21.04\nAGTAGTAGTGTAGGTATAAGCTT\t-14.14\nGTAGTAGTGTAGGTATAAGCTTT\t-26.64\nTAGTAGTGTAGGTATAAGCTTTC\t-41.24\nAGTAGTGTAGGTATAAGCTTTCA\t-25.18\nGTAGTGTAGGTATAAGCTTTCAT\t-28.43\n'),
    (9, 6, 'GCAGTTTCCAGAAAATGGAGTATCG CAACAT------ CACTTAAAGTACCCTGCTTCAAAGT', 5, 'GGAGTATCG\t-6.39\nGAGTATCGC\t-13.21\nAGTATCGCA\t-30.25\nGTATCGCAA\t-32.36\nTATCGCAAC\t-30.12\nATCGCAACA\t-8.10\nTCGCAACAT\t-12.13\nCGCAACATC\t-28.77\nGCAACATCA\t-22.62\nCAACATCAC\t-25.68\nAACATCACT\t-9.94\nACATCACTT\t-17.31\nCATCACTTA\t-31.85\nATCACTTAA\t-40.66\nTCACTTAAA\t-23.74\nCACTTAAAG\t-10.65\nACTTAAAGT\t-8.10\nCTTAAAGTA\t-28.87\nTTAAAGTAC\t-31.93\nTAAAGTACC\t-30.43\nAAAGTACCC\t1.37\nAAGTACCCT\t-16.08\nAGTACCCTG\t-37.54\nGTACCCTGC\t-28.38\nTACCCTGCT\t-33.71\nACCCTGCTT\t-11.66\nCCCTGCTTC\t-33.79\nCCTGCTTCA\t-31.95\nCTGCTTCAA\t-13.25\nTGCTTCAAA\t-29.19\nGCTTCAAAG\t-19.49\nCTTCAAAGT\t-8.45\n'),
))
def test_maxentscan(w, y, seq, scan_type, result):
    score = md_utilities.maxentscan(w, y, seq, scan_type)
    assert score[0] == result


@pytest.mark.parametrize(('chrom', 'strand', 'scan_type', 'positions', 'result'), (
    (11, '+', 3, {'segment_start': 77201448, 'segment_end': 77201638}, [5.40, 'cactcacctctgctctacagCAG']),
    (11, '+', 5, {'segment_start': 77201448, 'segment_end': 77201638}, [7.64, 'GTGgtatgt']),
    (1, '-', 3, {'segment_start': 216247226, 'segment_end': 216246585}, [8.95, 'taaatatattttatctttagGGC']),
    (1, '-', 5, {'segment_start': 216247226, 'segment_end': 216246585}, [10.77, 'CAGgtaaga']),
    (5, '-', 3, {'segment_start': 34005899, 'segment_end': 34005756}, [7.95, 'atcgttacttttctcttaagGTG']),
    (5, '-', 5, {'segment_start': 34005899, 'segment_end': 34005756}, [9.80, 'CAGgtatgt'])
))
def test_get_maxent_natural_sites_scores(chrom, strand, scan_type, positions, result):
    maxent_natural = md_utilities.get_maxent_natural_sites_scores(chrom, strand, scan_type, positions)
    assert maxent_natural == result


def test_lovd_error_html():
    html = md_utilities.lovd_error_html('test')
    assert '<td class="w3-left-align" style="vertical-align:middle;">test</td>' in html


# @pytest.mark.parametrize(('record', 'result'), (
#     ('hsa-miR-548j-3p;hsa-miR-548j-3p;hsa-miR-548x-3p;hsa-miR-548ah-3p;\
# hsa-miR-548am-3p', "<a href='http://www.mirbase.org/cgi-bin/mirna_entry.pl?acc=hsa-miR-548j-3p' target='_blank' title='Link to miRBase'>miR-548j-3p</a><br /><a href='http://www.mirbase.org/cgi-bin/mirna_entry.pl?acc=hsa-miR-548x-3p' target='_blank' title='Link to miRBase'>miR-548x-3p</a><br /><a href='http://www.mirbase.org/cgi-bin/mirna_entry.pl?acc=hsa-miR-548ah-3p' target='_blank' title='Link to miRBase'>miR-548ah-3p</a><br /><a href='http://www.mirbase.org/cgi-bin/mirna_entry.pl?acc=hsa-miR-548am-3p' target='_blank' title='Link to miRBase'>miR-548am-3p</a><br />"),
#     ('hsa-miR-548o-3p', "<a href='http://www.mirbase.org/cgi-bin/mirna_entry.pl?acc=hsa-miR-548o-3p' target='_blank' title='Link to miRBase'>miR-548o-3p</a><br />"),
#     ('.', '.')
# ))
@pytest.mark.parametrize(('record', 'result'), (
    ('hsa-miR-548j-3p;hsa-miR-548j-3p;hsa-miR-548x-3p;hsa-miR-548ah-3p;\
hsa-miR-548am-3p', "<a href='https://mirbase.org/results/?query=hsa-miR-548j-3p' target='_blank' title='Link to miRBase'>miR-548j-3p</a><br /><a href='https://mirbase.org/results/?query=hsa-miR-548x-3p' target='_blank' title='Link to miRBase'>miR-548x-3p</a><br /><a href='https://mirbase.org/results/?query=hsa-miR-548ah-3p' target='_blank' title='Link to miRBase'>miR-548ah-3p</a><br /><a href='https://mirbase.org/results/?query=hsa-miR-548am-3p' target='_blank' title='Link to miRBase'>miR-548am-3p</a><br />"),
    ('hsa-miR-548o-3p', "<a href='https://mirbase.org/results/?query=hsa-miR-548o-3p' target='_blank' title='Link to miRBase'>miR-548o-3p</a><br />"),
    ('.', '.')
))
def test_format_mirs(record, result):
    totest = md_utilities.format_mirs(record)
    print('-{}'.format(totest))
    assert re.split(r'\s+', result) == re.split(r'\s+', totest)


@pytest.mark.parametrize(('api_key', 'result'), (
    ('random', 'Invalid API key'),
    ('ahkgs6!jforjsge%hefqvx,v;:dlzmpdtshenicldje', 'Bad chars in API key'),
    ('ahkgs69jforjsgeghefqvx5vggdlzmpdtshenicldje', 'Unknown API key or unactivated account'),
    ('', 'mobidetails'),
    (None, 'No API key provided'),
))
def test_check_api_key(app, api_key, result):
    with app.app_context():
        with app.test_request_context():
            g.user = None
            db_pool, db = get_db()
            if api_key == '':
                curs = db.cursor(cursor_factory=psycopg2.extras.DictCursor)
                curs.execute(
                    """
                    SELECT api_key
                    FROM mobiuser
                    WHERE email = 'mobidetails@chu-montpellier.fr'
                    """
                )
                res = curs.fetchone()
                if res is not None:
                    api_key = res['api_key']
            check = md_utilities.check_api_key(db, api_key)
            db_pool.putconn(db)
            if 'mobidetails_error' in check:
                assert result == check['mobidetails_error']
            else:
                print(check['mobiuser'])
                assert result == check['mobiuser'][4]


@pytest.mark.parametrize(('caller', 'result'), (
    ('random', 'Invalid caller submitted'),
    ('', 'Invalid caller submitted'),
    (None, 'Invalid caller submitted'),
    ('browser', 'Valid caller'),
    ('cli', 'Valid caller')
))
def test_check_caller(caller, result):
    assert md_utilities.check_caller(caller) == result


def test_get_api_key(app):
    with app.app_context():
        db_pool, db = get_db()
        curs = db.cursor(cursor_factory=psycopg2.extras.DictCursor)
        db_pool.putconn(db)
        g.user = None        
        assert len(md_utilities.get_api_key(curs)) == 43
        user_object = md_utilities.get_api_key(curs, None, 'user_object')
        print(user_object)
        assert len(user_object['api_key']) == 43


@pytest.mark.parametrize(('api_key'), (
    ('test'),
    (''),
))
def test_get_api_key_from_request(client, app, api_key):
    """
    test api token retrieval either from headers
    """
    if api_key == '':
        api_key = get_generic_api_key()
    headers = {
        'Authorization': 'Bearer {0}'.format(api_key)
    }
    with app.test_request_context(headers=headers):
        assert md_utilities.get_api_key_from_request(request) == api_key


@pytest.mark.parametrize(('criterion', 'color'), (
    ('PVS1', 'w3-red'),
    ('PS5', 'w3-red'),
    ('PM2', 'w3-deep-orange'),
    ('PP2', 'w3-orange'),
    ('BS1', 'w3-green'),
    ('BA1', 'w3-green'),
    ('BP4', 'w3-teal'),
    (1, None),
    ('BBR', None)
))
def test_get_acmg_criterion_color(criterion, color):
    assert md_utilities.get_acmg_criterion_color(criterion) == color


# @pytest.mark.parametrize(('gene_symbol', 'nm_acc', 'c_name', 'prediction'), (
#     ('USH2A', 'NM_206933', 'c.2276G>T', 'NTR'),
# ))
def test_run_spip(app):
    with app.app_context():
        db_pool, db = get_db()
        curs = db.cursor(cursor_factory=psycopg2.extras.DictCursor)
        curs.execute(
            """
            SELECT id, gene_symbol, refseq, c_name
            FROM variant_feature
            WHERE c_name <> 'c.2del'
            ORDER BY random()
            LIMIT 15
            """
        )
        res = curs.fetchall()
        db_pool.putconn(db)
        for var in res:
            spip_results = md_utilities.run_spip(
                var['gene_symbol'], var['refseq'], var['c_name'], var['id']
            )
            print(spip_results)
            assert 'Interpretation' in spip_results
            dict_spip = md_utilities.format_spip_result(spip_results, 'cli')
            print(dict_spip)
            assert isinstance(dict_spip, dict)


def test_get_running_mode(app):
    with app.app_context():
        assert md_utilities.get_running_mode() in ['on', 'maintenance']


def test_get_tinyurl_api_key(app):
    with app.app_context():
        tinyurl_api_key = md_utilities.get_tinyurl_api_key()
        assert len(tinyurl_api_key) == 60
        assert re.search(r'^\w+$', tinyurl_api_key)


def test_get_vv_token(app):
    with app.app_context():
        vv_token = md_utilities.get_vv_token()
        assert len(vv_token) == 168
        assert re.search(r'^[\w\.-]+$', vv_token)


@pytest.mark.parametrize(('c_name', 'cpos', 'sub'), (
    ('c.928G>A', '928', 'G>A'),
    ('928G>A', '928', 'G>A'),
    ('1239Phe', None, None),
    ('928G>X', None, None),
    ('928G>>A', None, None),
    ('c928G>>A', None, None),
))
def test_decompose_snvs_cname(c_name, cpos, sub):
    assert cpos == md_utilities.decompose_snvs_cname(c_name)[0]
    assert sub == md_utilities.decompose_snvs_cname(c_name)[1]


@pytest.mark.parametrize(('p_name', 'aa1', 'ppos', 'aa2'), (
    ('Pro1239Phe', 'P', '1239', 'F'),
    ('Pro1239X', None, None, None),
    ('1239Phe', None, None, None)
))
def test_decompose_missense(p_name, aa1, ppos, aa2):
    assert aa1 == md_utilities.decompose_missense(p_name)[0]
    assert ppos == md_utilities.decompose_missense(p_name)[1]
    assert aa2 == md_utilities.decompose_missense(p_name)[2]


@pytest.mark.parametrize(('p_name', 'aa1', 'ppos', 'aa2'), (
    ('P1239F', 'P', '1239', 'F'),
    ('Pro1239X', None, None, None),
    ('1239Phe', None, None, None)
))
def test_decompose_missense_one_letter(p_name, aa1, ppos, aa2):
    assert aa1 == md_utilities.decompose_missense_one_letter(p_name)[0]
    assert ppos == md_utilities.decompose_missense_one_letter(p_name)[1]
    assert aa2 == md_utilities.decompose_missense_one_letter(p_name)[2]


@pytest.mark.parametrize(('incoming_url', 'outcoming_url'), (
    ('http://mddev.pmmg.priv:5001/variant/8#',
        'http://mddev.pmmg.priv:5001/variant/8#'),
    ('http://mddev.pmmg.priv:5001/variant/8#splicing',
        'http://mddev.pmmg.priv:5001/variant/8#splicing'),
    ('http://mddev.pmmg.priv:5001/gene/USH2A#',
        'http://mddev.pmmg.priv:5001/gene/USH2A#'),
    ('https://mobidetails.chu-montpellier.fr/gene/USH2A#',
        'https://mobidetails.chu-montpellier.fr/gene/USH2A#'),
    ('https://mobidetails.chu-montpellier.fr/variant/8#splicing',
        'https://mobidetails.chu-montpellier.fr/variant/8#splicing'),
    ('/favourite',
        '/favourite'),
    ('/favourite#case',
        '/favourite#case'),
))
def test_build_redirect_url(incoming_url, outcoming_url):
    assert outcoming_url == md_utilities.build_redirect_url(incoming_url)


@pytest.mark.parametrize(('gene_symbol', 'result'), (
    ('USH2A', 'GN005'),
    ('TTN', None),
))
def test_get_clingen_criteria_specification_id(gene_symbol, result):
    assert md_utilities.get_clingen_criteria_specification_id(gene_symbol) == result


def test_spliceai_internal_api_hello():
    print(md_utilities.spliceai_internal_api_hello())
    assert isinstance(md_utilities.spliceai_internal_api_hello(), bool)


def test_bgzip_data_onto_file():
    data = """track test
chr1	77215209	77215210	-0.0
chr1	77215210	77215211	-0.0
chr1	77215211	77215212	-0.0
chr1	77215212	77215213	-0.0
chr1	77215213	77215214	0.0008999999845400453
chr1	77215214	77215215	-0.0
chr1	77215215	77215216	-0.0
chr1	77215216	77215217	-0.0
chr1	77215217	77215218	-0.0
chr1	77215218	77215219	-0.0
chr1	77215219	77215220	-0.0
chr1	77215220	77215221	9.999999747378752e-05
chr1	77215221	77215222	-0.0
chr1	77215222	77215223	0.0003000000142492354
chr1	77215223	77215224	-0.0
chr1	77215224	77215225	-0.0
"""
    file = '{0}variants/test.bedGraph.gz'.format(
        md_utilities.local_files['spliceai_folder']['abs_path']
    )
    assert md_utilities.bgzip_data_onto_file(data, file) == 'ok'


def test_create_tabix_index():
    bedgraph_file = '{0}variants/test.bedGraph.gz'.format(
        md_utilities.local_files['spliceai_folder']['abs_path']
    )
    assert 'ok' == md_utilities.create_tabix_index(bedgraph_file)


@pytest.mark.parametrize(('chr', 'transcript', 'result'), (
    (1, 'NM_000260.4', 'ok'),
    # (1, 'NM_000260.72', 'not ok'),
    # ('y', 'not ok'),
))
def test_build_compress_bedgraph_from_raw_spliceai(chr, transcript, result):
    header = 'track name="spliceAI" type=bedGraph description="spliceAI predictions for {0}     acceptor_sites = positive_values       donor_sites = negative_values" visibility=full windowingFunction=maximum color=200,100,0 altColor=0,100,200 priority=20 autoScale=off viewLimits=-1:1 darkerLabels=on\n'.format(transcript)
    file_basename = '{0}transcripts/{1}'.format(
        md_utilities.local_files['spliceai_folder']['abs_path'],
        transcript
    )
    assert md_utilities.build_compress_bedgraph_from_raw_spliceai(chr, header, file_basename) == result


# deprecated 20230704 we need compressed bedgraphs
def test_build_bedgraph_from_raw_spliceai():
    header1 = 'browser position chr1:215622891-216423448\n'
    header2 = 'track name="spliceAI" type=bedGraph description="spliceAI predictions for NM_206933.4     acceptor_sites = positive_values       donor_sites = negative_values" visibility=full windowingFunction=maximum color=200,100,0 altColor=0,100,200 priority=20 autoScale=off viewLimits=-1:1 darkerLabels=on\n'
    file_basename = '{0}transcripts/NM_206933.4'.format(
        md_utilities.local_files['spliceai_folder']['abs_path']
    )
    assert md_utilities.build_bedgraph_from_raw_spliceai(1, header1, header2, file_basename) == 'ok'


@pytest.mark.parametrize(('yn_value', 'result'), (
    ('Yes', True),
    ('yes', True),
    ('y', True),
    ('No', False)
))
def test_translate_yn_to_bool(yn_value, result):
    assert md_utilities.translate_yn_to_bool(yn_value) == result


@pytest.mark.parametrize(('gene_symbol', 'is_oncogene', 'is_tumor_suppressor'), (
    ('FBXW7', False, True),
    ('NOTCH1', True, True),
    ('USH2A', False, False)
))
def test_get_oncokb_genes_info(gene_symbol, is_oncogene, is_tumor_suppressor):
    oncokb_dict =  md_utilities.get_oncokb_genes_info(gene_symbol)
    print(oncokb_dict)
    assert oncokb_dict['is_oncogene'] == is_oncogene
    assert oncokb_dict['is_tumor_suppressor'] == is_tumor_suppressor


@pytest.mark.parametrize(('hgnc_id', 'is_frog'), (
    (12829, True),
    (1749, False),
    ('USH2A', False),
    (-117, False),
))
def test_is_frog_gene(hgnc_id, is_frog):
    is_frog_gene = md_utilities.is_frog_gene(hgnc_id)
    print(is_frog_gene)
    assert is_frog_gene == is_frog


@pytest.mark.parametrize(('hgnc_id', 'nc_var', 'field', 'is_frog'), (
    (11998, 'NC_000017.10:g.41245900T>G', 'link', 'https://frog-db.fr/variant/NC_000017.10%3Ag.41245900T%3EG/general'),
    (11998, 'NC_000017.10:g.41245900T>', 'error', 'Variant not found'),
    (11997, 'NC_000017.10:g.41245900T>G', 'error', 'Gene not found'),
    ('USH2A', 'NC_000017.10:g.41245900T>G', 'error', 'Gene not found'),
    (-117, 'NC_000017.10:g.41245900T>G', 'error', 'Gene not found'),
))
def test_frog_variant_link(app, hgnc_id, nc_var, field, is_frog):
    with app.app_context():
        frog_variant = md_utilities.frog_variant_link(hgnc_id, nc_var)
        print(frog_variant)
        assert frog_variant[field] == is_frog


@pytest.mark.parametrize(('gene_symbol', 'transcript', 'is_mane', 'is_mane_plus_clinical', 'is_refseq_select'), (
    ('PCDH15', 'NM_001384140.1', True, False, True),
    ('PCDH15','NM_001142769.2', False, False, True),
    ('PCDH15','NM_033056.4', False, True, False),
    ('PCDH15','NM_033056.3', False, False, False),
    ('DYSF', 'NM_001130987.2', True, False, True),
    ('DYSF','NM_003494.4', False, True, False),
    ('DYSF','NM_001130987.1', False, False, False),
    ('USH2A','NM_206933.4', True, False, True)
))
def test_get_transcript_road_signs(app, gene_symbol, transcript, is_mane, is_mane_plus_clinical, is_refseq_select):
    with app.app_context():
        db_pool, db = get_db()
        curs = db.cursor(cursor_factory=psycopg2.extras.DictCursor)
        curs.execute(
            """
            SELECT refseq
            FROM gene
            WHERE gene_symbol = %s
            AND refseq = %s
            """,
            (gene_symbol, transcript)
        )
        gene_info = curs.fetchall()
        db_pool.putconn(db)
        transcript_road_signs = md_utilities.get_transcript_road_signs(gene_symbol, gene_info)
        print (transcript_road_signs[transcript])
        assert transcript_road_signs[transcript]['mane_select'] == is_mane
        assert transcript_road_signs[transcript]['mane_plus_clinical'] == is_mane_plus_clinical
        assert transcript_road_signs[transcript]['refseq_select'] == is_refseq_select


@pytest.mark.parametrize(('gene_symbol', 'gene_info', 'is_coding'), (
    ('USH2A', None, True),
    ('RNU4ATAC', None, False),
    ('RUN4ATAQ', None, False)
))
def test_is_coding_gene(app, gene_symbol, gene_info, is_coding):
    with app.app_context():
        db_pool, db = get_db()
        assert md_utilities.is_coding_gene(db, gene_symbol, gene_info) == is_coding
        db_pool.putconn(db)
    
@pytest.mark.parametrize(('chromosome', 'position', 'strand', 'is_inbed'), (
    ('chr1', '963110', '+', False),
    ('chr1', '963110', '-', False),
    ('chr1', 963110, '+', False),
    ('1', '963110', '+', True),
    ('1', 963110, '+', True),
    ('1', '963110', '-', False),
    ('1', 963108, '+', False)
))
def test_check_position_in_bed(chromosome, position, strand, is_inbed):
    assert md_utilities.check_position_in_bed(md_utilities.local_files['exons_enhancers']['abs_path'], chromosome, position, strand) == is_inbed


def _make_sai2_row(chrom, pos, ref, alt, strand, summary='0.00', overrides=None):
    row = [chrom, str(pos), ref, alt, strand]
    # 4 x 12-col 1D blocks: 3 deltas, 3 refs, 3 alts, 3 dists
    for _ in range(4):
        row.extend(['-0.0', '-0.0', '-0.0', '0.0', '0.0', '0.0', '0.0', '0.0', '0.0', '-32761', '-32761', '-32761'])
    # 2 x 15-col 2D blocks: 3 deltas, 3 refs, 3 alts, 3 d_dists, 3 a_dists
    for _ in range(2):
        row.extend(['-0.0', '-0.0', '-0.0', '0.0', '0.0', '0.0', '0.0', '0.0', '0.0',
                    '-32761', '-32761', '-32761', '-32761', '-32761', '-32761'])
    row.append(str(summary))
    if overrides:
        for idx, val in overrides.items():
            row[idx] = str(val)
    return row


def test_parse_spliceai2_record_minus_strand_and_skipping():
    # Minus-strand 3-exon gene: Ex1 (5000..5100), Ex2 (3000..3119, 120 bp), Ex3 (1000..1100)
    # Canonical STAR intron anchors on '-' strand: Ex1 c5=4999; Ex2 c3=3120, c5=2999; Ex3 c3=1101
    vv_tx = {
        'tx_start': 1000,
        'tx_end': 5100,
        'exons': [
            {'num': 1, 'start': 5000, 'end': 5100},
            {'num': 2, 'start': 3000, 'end': 3119},
            {'num': 3, 'start': 1000, 'end': 1100},
        ]
    }
    pos = 3120
    row = _make_sai2_row('chr3', pos, 'T', 'C', '-', summary='0.72', overrides={
        17: '0.02', 20: '0.89', 23: '0.87', 26: '1879',  # tiny DL -0.02 at Ex1 c5 (must not tag JG)
        29: '0.44', 32: '0.02', 35: '0.46', 38: '12',    # AG +0.44 at cryptic 3'ss (3132)
        41: '0.72', 44: '0.96', 47: '0.24', 50: '0',     # AL -0.72 at canonical Ex2 c3 (3120)
        53: '0.45', 56: '0.01', 59: '0.46', 62: '1879', 65: '12',
        54: '0.31', 57: '0.02', 60: '0.33', 63: '1879', 66: '-2019',
        68: '0.51', 71: '0.95', 74: '0.44', 77: '1879', 80: '0',
        69: '0.17', 72: '0.17', 75: '0.00', 78: '1879', 81: '-2019',  # non-canon loss < 0.25 hidden from outcomes
    })
    res = md_utilities.parse_spliceai2_record(row, pos, 'T', 'C', '-', vv_tx, 'NM_000001.1', 'c.101-1A>G')
    assert res is not None
    assert res['zeroDefault'] is False
    assert res['top1DTag'] == 'AL, +0'
    feats = [o['feat'] for o in res['outcomes']]
    assert any("Cryptic 3'ss (Exon 2, +12 bp)" in f for f in feats)
    assert any('Exon 2 skipping' in f for f in feats)
    assert any('Canonical loss (Exon 1->Exon 2)' in f for f in feats)
    # Non-canonical loss < 0.25 must stay out of primary outcomes (still in full6)
    assert not any('Non-canonical' in f for f in feats)
    assert res['full6'][5]['ranks'][1]['delta'] == '-0.17'
    # Typed same-polarity match_1d_site: Exon 2 skipping binds causal AL -0.72 on skipped Ex2 (NOT micro-noise DL -0.02 on Ex1)
    skip_out = [o for o in res['outcomes'] if 'Exon 2 skipping' in o['feat']][0]
    assert skip_out['sDelta'] == '-0.72'
    assert skip_out['sSub'] == '(AL, 0 bp)'
    assert skip_out['sLines'] == [{'delta': '-0.72', 'color': '#FF0000', 'sub': '(AL, 0 bp)'}]
    crypt_out = [o for o in res['outcomes'] if "Cryptic 3'ss" in o['feat']][0]
    assert crypt_out['sDelta'] == '+0.44'
    loss_out = [o for o in res['outcomes'] if 'Canonical loss' in o['feat']][0]
    assert loss_out['id'] == 'l1'
    assert loss_out['jDelta'] == '-0.51'
    assert loss_out['jSub'] == '(from 0.95 to 0.44)'
    assert 'from 0.95 to 0.44' in loss_out['desc']
    assert loss_out['sDelta'] == '-0.72'
    assert 'from 0.96 to 0.24' in res['full6'][3]['ranks'][0]['detail']
    assert 'from 0.01 to 0.46' in res['full6'][4]['ranks'][0]['detail']
    # Linear-usage ALT exon scaling: flanking anchor exons stay intact (1.0), skipped Ex2 scales by (0.46/0.95)**3 -> clamped 0.25
    ex_by_num = {e['num']: e for e in res['exons']}
    assert 'altScale' not in ex_by_num[1]
    assert 'altScale' not in ex_by_num[3]
    assert abs(ex_by_num[2]['altScale'] - 0.25) < 1e-6
    # Multi-oid 1D binding: Ex1 donor (4999) is shared by o1, o2, l1; cryptic AG (3132) belongs only to o1
    s_ex1_don = [s for s in res['sites1D'] if s['type'] == 'don' and s['pos'] == 4999][0]
    assert set(s_ex1_don['oids']) == {'o1', 'o2', 'l1'}
    s_crypt_acc = [s for s in res['sites1D'] if s['type'] == 'acc' and s['pos'] == 3132][0]
    assert s_crypt_acc['oids'] == ['o1']
    # Unmeasured canonical junctions and 1D sites must never invent 0.95 scores
    unm_jxns = [j for j in res['altJxns'] if j.get('unmeasured')]
    assert unm_jxns and all(j['score'] is None for j in unm_jxns)
    unm_sites = [s for s in res['sites1D'] if s.get('unmeasured')]
    assert unm_sites and all('alt' not in s for s in unm_sites)
    # Verify '-0.0' sentinel slots are excluded from full6 ranks
    assert res['full6'][0]['ranks'] == [None, None, None]
    assert res['full6'][3]['ranks'][0]['delta'] == '-0.72'
    assert res['full6'][3]['ranks'][1] is None


def test_parse_spliceai2_record_pseudo_exon_and_guards():
    # Plus-strand 2-exon gene: Ex1 (1000..1100, c5=1101), Ex2 (5000..5100, c3=4999)
    vv_tx = {
        'tx_start': 1000,
        'tx_end': 5100,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},
            {'num': 2, 'start': 5000, 'end': 5100},
        ]
    }
    pos = 2597
    row_pe = _make_sai2_row('chr10', pos, 'C', 'T', '+', summary='0.64', overrides={
        5: '0.64', 8: '0.02', 11: '0.66', 14: '0',
        53: '0.58', 56: '0.01', 59: '0.59', 62: str(1101 - pos), 65: str(2500 - pos),
        54: '0.61', 57: '0.01', 60: '0.62', 63: '0', 66: str(4999 - pos),
    })
    res_pe = md_utilities.parse_spliceai2_record(row_pe, pos, 'C', 'T', '+', vv_tx, 'NM_000002.1')
    assert any('Cryptic exon (Exon 1-Exon 2)' in o['feat'] for o in res_pe['outcomes'])
    assert any('+96 bp intronic inclusion' in o['desc'] for o in res_pe['outcomes'])
    assert res_pe['plotData']['outcomes'][0]['optLabel'] == 'Pseudo-exon Exon 1\u20132 (+96 bp, in-frame)'
    assert any(e.get('pseudo') and e['start'] == 2501 and e['end'] == 2596 and e['oid'] == 'o1' for e in res_pe['exons'])

    row_oob = _make_sai2_row('chr10', 800, 'A', 'G', '+', summary='0.40', overrides={
        5: '0.40', 8: '0.0', 11: '0.40', 14: '0',
    })
    res_oob = md_utilities.parse_spliceai2_record(row_oob, 800, 'A', 'G', '+', vv_tx, 'NM_000002.1')
    assert res_oob['outcomes'][0]['feat'].startswith('Outside NM_000002.1 bounds')

    # Intra-insertion guard requires ref == 0.0 (true intra-insertion)
    row_ins = _make_sai2_row('chr10', 2000, 'A', 'AGGTAA', '+', summary='0.55', overrides={
        53: '0.55', 56: '0.0', 59: '0.55', 62: '0', 65: str(4999 - 2000),
    })
    res_ins = md_utilities.parse_spliceai2_record(row_ins, 2000, 'A', 'AGGTAA', '+', vv_tx, 'NM_000002.1')
    assert res_ins['outcomes'][0]['feat'] == 'Intra-insertion junction gain:'

    # Anchor-base insertion with ref > 0.0 is NOT intra-insertion (must classify as Canonical reinforcement)
    row_ins_anchor = _make_sai2_row('chr10', 1101, 'G', 'GTT', '+', summary='0.30', overrides={
        53: '0.30', 56: '0.40', 59: '0.70', 62: '0', 65: str(4999 - 1101),
    })
    res_ins_anchor = md_utilities.parse_spliceai2_record(row_ins_anchor, 1101, 'G', 'GTT', '+', vv_tx, 'NM_000002.1')
    assert res_ins_anchor['outcomes'][0]['feat'] == 'Canonical reinforcement (Exon 1->Exon 2):'

    # VCF anchor-base deletion at first base of a +4 bp exon extension -> net +3 bp (3n, not frameshift!)
    row_del_ext = _make_sai2_row('chr10', 1100, 'GA', 'G', '+', summary='0.50', overrides={
        53: '0.50', 56: '0.01', 59: '0.51', 62: '5', 65: str(4999 - 1100),  # dPos=1105 (+4 bp ext), del at 1101 => +3 bp
    })
    res_del_ext = md_utilities.parse_spliceai2_record(row_del_ext, 1100, 'GA', 'G', '+', vv_tx, 'NM_000002.1')
    assert "Cryptic 5'ss (Exon 1, +3 bp):" in res_del_ext['outcomes'][0]['feat']
    assert res_del_ext['outcomes'][0]['phase'] == 'multiple of 3 bp, frame-preserving length; check PTC'

    # +/-32.7 kb window guard triggers even when a tiny 0.01 JG noise slot is present
    vv_wide = {
        'tx_start': 1000,
        'tx_end': 90000,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},
            {'num': 2, 'start': 40000, 'end': 40100},
            {'num': 3, 'start': 89900, 'end': 90000},
        ]
    }
    row_win = _make_sai2_row('chr10', 40101, 'G', 'A', '+', summary='0.60', overrides={
        53: '0.01', 56: '0.0', 59: '0.01', 62: '10', 65: '200',  # noise JG must not block +/-32.7 kb guard or become o1
        68: '0.60', 71: '0.95', 74: '0.35', 77: '0', 80: str(89899 - 40101),
    })
    res_win = md_utilities.parse_spliceai2_record(row_win, 40101, 'G', 'A', '+', vv_wide, 'NM_000003.1')
    assert res_win['outcomes'][0]['feat'].startswith('Canonical loss')
    assert 'beyond +/-32.7 kb window' in res_win['outcomes'][0]['desc']


def test_parse_spliceai2_record_met_exon14_real_tsv():
    # Real GRCh38 tabix row for NM_000245.4(MET):c.3028+1G>A (chr7:116771990 G>A, '+' strand)
    vv_met = {
        'tx_start': 116672196,
        'tx_end': 116798386,
        'exons': [
            {'num': 13, 'start': 116771500, 'end': 116771654},
            {'num': 14, 'start': 116771849, 'end': 116771989},
            {'num': 15, 'start': 116774881, 'end': 116775111},
        ]
    }
    raw_met = (
        'chr7\t116771990\tG\tA\t+\t0.4\t0.25\t0.04\t0.08\t0.02\t0.01\t0.48\t0.27\t0.05\t'
        '-79\t129\t-64\t0.9\t0.02\t0.01\t0.9\t0.89\t0.88\t0.0\t0.87\t0.87\t0\t-335\t3122\t'
        '0.01\t0.01\t0.0\t0.05\t0.05\t0.01\t0.07\t0.05\t0.01\t1128\t4626\t108\t'
        '0.12\t0.02\t0.01\t0.87\t0.89\t0.87\t0.74\t0.86\t0.86\t-142\t2890\t5398\t'
        '0.56\t0.42\t0.27\t0.08\t0.07\t0.02\t0.64\t0.48\t0.28\t-335\t-79\t129\t2890\t2890\t2890\t'
        '0.87\t0.2\t0.07\t0.87\t0.87\t0.07\t0.0\t0.67\t0.0\t0\t-335\t0\t2890\t-142\t5398\t0.9'
    ).split('\t')
    res = md_utilities.parse_spliceai2_record(raw_met, 116771990, 'G', 'A', '+', vv_met, 'NM_000245.4', 'c.3028+1G>A')
    assert res is not None
    # Flanking exons 13 and 15 stay intact (1.0); skipped Exon 14 scales to (0.67 / 0.87)**3 = 0.457
    ex_by_num = {e['num']: e for e in res['exons']}
    assert 'altScale' not in ex_by_num[13]
    assert 'altScale' not in ex_by_num[15]
    assert abs(ex_by_num[14]['altScale'] - round((0.67 / 0.87) ** 3, 3)) < 1e-6
    assert abs(ex_by_num[14]['altScale'] - 0.457) < 1e-6
    # Verify both cryptic 5'ss outcomes show distinct offsets, explicit phase text, and 'from ... to ...' formatting
    feats = [o['feat'] for o in res['outcomes']]
    assert 'Exon 14 skipping:' in feats
    assert "Cryptic 5'ss (Exon 14, -79 bp):" in feats
    assert "Cryptic 5'ss (Exon 14, +129 bp):" in feats
    skip_o = [o for o in res['outcomes'] if o['feat'] == 'Exon 14 skipping:'][0]
    trunc_o = [o for o in res['outcomes'] if o['feat'] == "Cryptic 5'ss (Exon 14, -79 bp):"][0]
    assert skip_o['phase'] == 'multiple of 3 bp, frame-preserving length'
    assert skip_o['sDelta'] == '-0.90'
    assert skip_o['sSub'] == '(DL, 0 bp; AL -0.12, -142 bp)'
    assert skip_o['sLines'] == [
        {'delta': '-0.90', 'color': '#FF0000', 'sub': '(DL, 0 bp)'},
        {'delta': '-0.12', 'color': '#FFA020', 'sub': '(AL, -142 bp)'},
    ]
    assert trunc_o['phase'] == 'not a multiple of 3 bp, frameshift if coding'
    opt_labels = [o['optLabel'] for o in res['plotData']['outcomes']]
    assert opt_labels[0] == 'Exon 14 skipping (-141 bp, in-frame)'
    assert opt_labels[1] == "Exon 14 truncation (-79 bp, cryptic 5'ss, frameshift)"
    assert opt_labels[2] == "Exon 14 extension (+129 bp, cryptic 5'ss, in-frame)"
    assert opt_labels[3] == 'Canonical junction loss (Exon 14\u219215)'
    assert all('->' not in o['jSub'] for o in res['outcomes'] if o['jSub'])
    assert all('from ' in o['jSub'] for o in res['outcomes'] if o['jSub'])
    # Verify Exon 14 skipping (o1) binds flanking Ex13/Ex15 anchors AND causal lost DL/AL on skipped Exon 14
    o1_sites = [(s['type'], s['pos']) for s in res['sites1D'] if 'o1' in s['oids']]
    assert set(o1_sites) == {
        ('don', 116771655), ('acc', 116774880),
        ('don', 116771990), ('acc', 116771848)
    }
    # Verify plotData carries uppercased ref/alt for ACGT nucleotide track without altering top-level keys
    assert res['plotData']['ref'] == 'G'
    assert res['plotData']['alt'] == 'A'
    res_lower = md_utilities.parse_spliceai2_record(raw_met, 116771990, 'g', 'a', '+', vv_met, 'NM_000245.4')
    assert res_lower['plotData']['ref'] == 'G'
    assert res_lower['plotData']['alt'] == 'A'


def test_parse_spliceai2_record_auto_region_enclosing_exons():
    # Case A: MET:c.-15+3300A>G-like Intron 1 pseudo-exon with weak Ex1->PE (+0.09 < 0.10) and strong PE->Ex2 (+0.22)
    vv_met_pe = {
        'tx_start': 116672196,
        'tx_end': 116710150,
        'exons': [
            {'num': 1, 'start': 116672196, 'end': 116672500},
            {'num': 2, 'start': 116700000, 'end': 116700150},
            {'num': 3, 'start': 116710000, 'end': 116710150},
        ]
    }
    pos_pe = 116675800
    row_pe = _make_sai2_row('chr7', pos_pe, 'A', 'G', '+', summary='0.22', overrides={
        5: '0.22', 8: '0.00', 11: '0.22', 14: '0',
        29: '0.09', 32: '0.00', 35: '0.09', 38: str(116675699 - pos_pe),
        53: '0.22', 56: '0.00', 59: '0.22', 62: '1', 65: str(116699999 - pos_pe),
        54: '0.09', 57: '0.00', 60: '0.09', 63: str(116672501 - pos_pe), 66: str(116675699 - pos_pe),
        55: '0.01', 58: '0.00', 61: '0.01', 64: '1', 67: str(116709999 - pos_pe),  # 0.01 noise must not stretch view
    })
    res_pe = md_utilities.parse_spliceai2_record(
        row_pe, pos_pe, 'A', 'G', '+', vv_met_pe, 'NM_000245.4', 'c.-15+3300A>G'
    )
    assert res_pe is not None
    assert res_pe['outcomes'][0]['feat'] == 'Cryptic exon (Exon 1-Exon 2):'
    assert res_pe['plotData']['coreRegion'] == [116672196, 116700150]
    assert res_pe['autoRegion'][0] < 116672196
    assert res_pe['autoRegion'][1] > 116700150
    assert res_pe['plotData']['autoRegion'] == res_pe['autoRegion']
    ex_nums_pe = [e['num'] for e in res_pe['exons'] if not e.get('pseudo')]
    assert 1 in ex_nums_pe and 2 in ex_nums_pe

    # Case B (+ strand): unilateral intronic variant inside a giant 60 kb intron (Ex2 > 45 kb away)
    vv_giant_plus = {
        'tx_start': 1000,
        'tx_end': 65100,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},
            {'num': 2, 'start': 61101, 'end': 61200},
            {'num': 3, 'start': 65000, 'end': 65100},
        ]
    }
    pos_gp = 10000  # 51.1 kb from Ex2 (>45 kb), unilateral gain from Ex1 c5=1101 -> 10000
    row_gp = _make_sai2_row('chr7', pos_gp, 'A', 'G', '+', summary='0.45', overrides={
        29: '0.45', 32: '0.00', 35: '0.45', 38: '0',
        53: '0.45', 56: '0.00', 59: '0.45', 62: str(1101 - pos_gp), 65: '0',
    })
    res_gp = md_utilities.parse_spliceai2_record(
        row_gp, pos_gp, 'A', 'G', '+', vv_giant_plus, 'NM_000111.1', 'c.100+8900A>G'
    )
    assert res_gp is not None
    assert [e['num'] for e in res_gp['exons'] if not e.get('pseudo')] == [1, 2]
    assert res_gp['plotData']['coreRegion'] == [1000, 61200]
    assert res_gp['autoRegion'][0] < 1000 and res_gp['autoRegion'][1] > 61200
    assert any(j['d'] == 1101 and j['a'] == 61100 and j.get('unmeasured') for j in res_gp['refJxns'])
    assert any(j['d'] == 1101 and j['a'] == 61100 and j.get('unmeasured') for j in res_gp['altJxns'])

    # Case B (- strand): unilateral intronic variant inside a giant 60 kb intron (Ex2 > 45 kb away)
    vv_giant_minus = {
        'tx_start': 1000,
        'tx_end': 65100,
        'exons': [
            {'num': 1, 'start': 65000, 'end': 65100},
            {'num': 2, 'start': 4900, 'end': 4999},
            {'num': 3, 'start': 1000, 'end': 1100},
        ]
    }
    pos_gm = 56000  # 51.0 kb from Ex2 (>45 kb), unilateral gain from Ex1 c5=64999 -> 56000
    row_gm = _make_sai2_row('chr3', pos_gm, 'T', 'C', '-', summary='0.45', overrides={
        29: '0.45', 32: '0.00', 35: '0.45', 38: '0',
        53: '0.45', 56: '0.00', 59: '0.45', 62: str(64999 - pos_gm), 65: '0',
    })
    res_gm = md_utilities.parse_spliceai2_record(
        row_gm, pos_gm, 'T', 'C', '-', vv_giant_minus, 'NM_000222.1', 'c.100+9000A>G'
    )
    assert res_gm is not None
    assert sorted(e['num'] for e in res_gm['exons'] if not e.get('pseudo')) == [1, 2]
    assert res_gm['plotData']['coreRegion'] == [4900, 65100]
    assert res_gm['autoRegion'][0] < 4900 and res_gm['autoRegion'][1] > 65100
    assert any(j['d'] == 64999 and j['a'] == 5000 and j.get('unmeasured') for j in res_gm['refJxns'])
    assert any(j['d'] == 64999 and j['a'] == 5000 and j.get('unmeasured') for j in res_gm['altJxns'])


def test_spliceai2_antisense_genes_and_builder(tmp_path):
    import os

    tsv_file = tmp_path / 'protein_coding_genes.tsv'
    tsv_file.write_text(
        '# GENCODE protein coding genes\n'
        'gene_id\tchrom\tgene_start\tgene_end\tstrand\n'
        'ENSG00000186092\tchr1\t65419\t71585\t+\n'
        'ENSG00000132780.12\tchr1\t45330000\t45340000\t-\n'
        'ENSG00000132781\tchr1\t45330000\t45340000\t+\n'
        'ENSG00000198888\tchrM\t3307\t4262\t+\n'
        'BAD_ID\tchr1\t100\t200\t+\n'
        'ENSG00000999999\tchr1\tnotanint\t200\t+\n'
    )
    tsv_path = str(tsv_file)

    # Exact 1-based closed interval boundaries on OR4F5 [65419, 71585] '+'
    assert md_utilities.get_spliceai2_antisense_genes('1', 65419, 'A', '+', tsv_path=tsv_path) == ['ENSG00000186092']
    assert md_utilities.get_spliceai2_antisense_genes('chr1', 71585, 'A', '+', tsv_path=tsv_path) == ['ENSG00000186092']
    assert md_utilities.get_spliceai2_antisense_genes('1', 65418, 'A', '+', tsv_path=tsv_path) == []
    assert md_utilities.get_spliceai2_antisense_genes('1', 71586, 'A', '+', tsv_path=tsv_path) == []
    # Strand filtering & MT -> chrM normalization
    assert md_utilities.get_spliceai2_antisense_genes('1', 65419, 'A', '-', tsv_path=tsv_path) == []
    assert md_utilities.get_spliceai2_antisense_genes('MT', 3500, 'G', '+', tsv_path=tsv_path) == ['ENSG00000198888']
    # Indel span overlap [65417, 65419] hits 65419
    assert md_utilities.get_spliceai2_antisense_genes('1', 65417, 'ACG', '+', tsv_path=tsv_path) == ['ENSG00000186092']
    # Version suffix stripping (.12 -> clean ENSG)
    assert md_utilities.get_spliceai2_antisense_genes('1', 45335000, 'C', '-', tsv_path=tsv_path) == ['ENSG00000132780']
    # Missing file returns [] gracefully without poisoning cache
    missing_path = str(tmp_path / 'does_not_exist.tsv')
    assert md_utilities.get_spliceai2_antisense_genes('1', 65419, 'A', '+', tsv_path=missing_path) == []
    assert missing_path not in md_utilities._SPLICEAI2_GENES_CACHE

    # mtime cache hit + reload after modification
    orig_mtime = os.stat(tsv_path).st_mtime
    assert tsv_path in md_utilities._SPLICEAI2_GENES_CACHE
    tsv_file.write_text(
        'gene_id\tchrom\tgene_start\tgene_end\tstrand\n'
        'ENSG00000186092\tchr1\t65419\t71585\t+\n'
        'ENSG00000222222.3\tchr1\t65419\t71585\t+\n'
    )
    os.utime(tsv_path, (orig_mtime + 5, orig_mtime + 5))
    reloaded = md_utilities.get_spliceai2_antisense_genes('chr1', 66000, 'A', '+', tsv_path=tsv_path)
    assert reloaded == ['ENSG00000186092', 'ENSG00000222222']

    # build_spliceai2_antisense_info: Case A (MUTYH/TOE1 already in otherIds on opposite '+' strand)
    opp_row = _make_sai2_row('chr1', 45335000, 'C', 'T', '+', summary='0.78')
    other_ids = [
        {'feature_id': 101, 'gene_symbol': 'MUTYH', 'refseq': 'NM_001128425.2', 'c_name': '536A>G', 'canonical': True, 'strand': '-'},
        {'feature_id': 202, 'gene_symbol': 'TOE1', 'refseq': 'NM_001370001.1', 'c_name': '100C>T', 'canonical': False, 'strand': '+'},
        {'feature_id': 201, 'gene_symbol': 'TOE1', 'refseq': 'NM_025077.4', 'c_name': '120C>T', 'canonical': True, 'strand': '+'},
    ]
    info_a = md_utilities.build_spliceai2_antisense_info(opp_row, '1-45335000-C-T', other_ids, tsv_path=tsv_path)
    assert info_a['score'] == '0.78'
    assert info_a['strand'] == '+'
    assert info_a['pseudoVcf'] == '1-45335000-C-T'
    assert [v['feature_id'] for v in info_a['mdVariants']] == [201, 202]
    assert info_a['ensgGenes'] == []

    # Case B (not in otherIds -> resolves ENSG IDs from TSV)
    opp_row_b = _make_sai2_row('chr1', 66000, 'A', 'G', '+', summary='0.42')
    info_b = md_utilities.build_spliceai2_antisense_info(opp_row_b, '1-66000-A-G', [], tsv_path=tsv_path)
    assert info_b['mdVariants'] == []
    assert info_b['ensgGenes'] == ['ENSG00000186092', 'ENSG00000222222']
    assert info_b['score'] == '0.42'
    assert info_b['color'] == md_utilities.get_splice_predictor_color('spliceai2', 0.42)

    # Case C (missing TSV -> ensgGenes empty, score/color/pseudoVcf preserved)
    info_c = md_utilities.build_spliceai2_antisense_info(opp_row_b, '1-66000-A-G', None, tsv_path=missing_path)
    assert info_c['ensgGenes'] == []
    assert info_c['pseudoVcf'] == '1-66000-A-G'
    assert info_c['score'] == '0.42'

    # Case D (malformed opposite_record -> None)
    assert md_utilities.build_spliceai2_antisense_info(['chr1', '100'], '1-100-A-G') is None


def test_get_gene_exons_from_vv_json_single_open(tmp_path, monkeypatch):
    import builtins

    vv_payload = {
        'transcripts': [
            {
                'reference': 'NM_000001.1',
                'genomic_spans': {
                    'NC_000007.14': {
                        'start_position': 1000,
                        'end_position': 5100,
                        'exon_structure': [
                            {'exon_number': 2, 'genomic_start': 5000, 'genomic_end': 5100},
                            {'exon_number': 1, 'genomic_start': 1000, 'genomic_end': 1100},
                        ]
                    }
                }
            },
            {
                'reference': 'NM_000002.1',
                'genomic_spans': {
                    'NC_000007.14': {
                        'start_position': 1000,
                        'end_position': 5100,
                        'exon_structure': [
                            {'exon_number': 1, 'genomic_start': 1000, 'genomic_end': 1100},
                            {'exon_number': 2, 'genomic_start': 3000, 'genomic_end': 3100},
                            {'exon_number': 3, 'genomic_start': 5000, 'genomic_end': 5100},
                        ]
                    }
                }
            },
            {
                'reference': 'NM_000003.1',
                'genomic_spans': {
                    'NC_000007.14': {
                        'start_position': 1000,
                        'end_position': 5100,
                        'exon_structure': [
                            {'exon_number': 1, 'genomic_start': 1000, 'genomic_end': 1150},
                            {'exon_number': 2, 'genomic_start': 5000, 'genomic_end': 5100},
                        ]
                    }
                }
            },
            {
                'reference': 'NM_999999.1',
                'genomic_spans': {
                    'NC_000007.14': {
                        'start_position': 1000,
                        'end_position': 5100,
                        'exon_structure': [
                            {'exon_number': 1, 'genomic_start': 1000, 'genomic_end': 1200},
                            {'exon_number': 2, 'genomic_start': 5000, 'genomic_end': 5100},
                        ]
                    }
                }
            },
            {
                'reference': 'NR_000004.1',
                'genomic_spans': {
                    'NC_000007.14': {
                        'start_position': 1000,
                        'end_position': 5100,
                        'exon_structure': [
                            {'exon_number': 1, 'genomic_start': 1000, 'genomic_end': 1100},
                            {'exon_number': 2, 'genomic_start': 5000, 'genomic_end': 5100},
                        ]
                    }
                }
            },
        ]
    }
    json_path = tmp_path / 'TESTGENE.json'
    json_path.write_text(json.dumps(vv_payload))

    monkeypatch.setitem(
        md_utilities.local_files['variant_validator'],
        'abs_path',
        '{0}/'.format(str(tmp_path))
    )

    real_open = builtins.open
    open_calls = []

    def counting_open(file_path, *args, **kwargs):
        if str(file_path).endswith('TESTGENE.json'):
            open_calls.append(str(file_path))
        return real_open(file_path, *args, **kwargs)

    monkeypatch.setattr(builtins, 'open', counting_open)

    curr_tx, alt_map = md_utilities.get_gene_exons_from_vv_json(
        'TESTGENE', 'NM_000001.1', 'NC_000007.14',
        allowed_transcripts={'NM_000001.1', 'NM_000002.1', 'NM_000003.1', 'NR_000004.1'}
    )
    assert len(open_calls) == 1
    assert curr_tx is not None
    assert [e['num'] for e in curr_tx['exons']] == [1, 2]
    assert set(alt_map.keys()) == {'NM_000002.1', 'NM_000003.1'}
    assert 'NM_999999.1' not in alt_map
    assert 'NR_000004.1' not in alt_map

    # Backward-compatible get_exons_from_vv_json still returns current_tx
    legacy_tx = md_utilities.get_exons_from_vv_json('TESTGENE', 'NM_000001.1', 'NC_000007.14')
    assert legacy_tx == curr_tx


def test_find_spliceai2_alt_transcripts_anti_noise_and_clinical_cases():
    # 1. MET Exon 14 real TSV: NM_000245.4 vs NM_000245.3 (5'/3' UTR drift) & NM_001127500.3 (distant Ex10 diff) -> ZERO alert
    met_curr = {
        'tx_start': 116672196,
        'tx_end': 116798386,
        'exons': [
            {'num': 1, 'start': 116672196, 'end': 116672500},
            {'num': 9, 'start': 116760000, 'end': 116760150},
            {'num': 10, 'start': 116762000, 'end': 116762140},  # 141 bp
            {'num': 11, 'start': 116765000, 'end': 116765120},
            {'num': 13, 'start': 116771500, 'end': 116771654},
            {'num': 14, 'start': 116771849, 'end': 116771989},
            {'num': 15, 'start': 116774881, 'end': 116775111},
            {'num': 21, 'start': 116796000, 'end': 116798386},
        ]
    }
    met_utr_drift = {
        'tx_start': 116672100,
        'tx_end': 116798500,
        'exons': [
            {'num': 1, 'start': 116672100, 'end': 116672500},  # 5' UTR TSS drift only (same c5)
            {'num': 9, 'start': 116760000, 'end': 116760150},
            {'num': 10, 'start': 116762000, 'end': 116762140},
            {'num': 11, 'start': 116765000, 'end': 116765120},
            {'num': 13, 'start': 116771500, 'end': 116771654},
            {'num': 14, 'start': 116771849, 'end': 116771989},
            {'num': 15, 'start': 116774881, 'end': 116775111},
            {'num': 21, 'start': 116796000, 'end': 116798500},  # 3' UTR poly-A drift only (same c3)
        ]
    }
    met_alt_ex10 = {
        'tx_start': 116672196,
        'tx_end': 116798386,
        'exons': [
            {'num': 1, 'start': 116672196, 'end': 116672500},
            {'num': 9, 'start': 116760000, 'end': 116760150},
            {'num': 10, 'start': 116762000, 'end': 116762194},  # +54 bp longer Exon 10 (195 bp)
            {'num': 11, 'start': 116765000, 'end': 116765120},
            {'num': 13, 'start': 116771500, 'end': 116771654},
            {'num': 14, 'start': 116771849, 'end': 116771989},
            {'num': 15, 'start': 116774881, 'end': 116775111},
            {'num': 21, 'start': 116796000, 'end': 116798386},
        ]
    }
    raw_met_ex14 = (
        'chr7\t116771990\tG\tA\t+\t0.4\t0.25\t0.04\t0.08\t0.02\t0.01\t0.48\t0.27\t0.05\t'
        '-79\t129\t-64\t0.9\t0.02\t0.01\t0.9\t0.89\t0.88\t0.0\t0.87\t0.87\t0\t-335\t3122\t'
        '0.01\t0.01\t0.0\t0.05\t0.05\t0.01\t0.07\t0.05\t0.01\t1128\t4626\t108\t'
        '0.12\t0.02\t0.01\t0.87\t0.89\t0.87\t0.74\t0.86\t0.86\t-142\t2890\t5398\t'
        '0.56\t0.42\t0.27\t0.08\t0.07\t0.02\t0.64\t0.48\t0.28\t-335\t-79\t129\t2890\t2890\t2890\t'
        '0.87\t0.2\t0.07\t0.87\t0.87\t0.07\t0.0\t0.67\t0.0\t0\t-335\t0\t2890\t-142\t5398\t0.9'
    ).split('\t')
    met_alt_map = {
        'NM_000245.3': met_utr_drift,
        'NM_001127500.3': met_alt_ex10,
    }
    assert md_utilities.find_spliceai2_alt_transcripts(
        raw_met_ex14, 116771990, 'G', 'A', '+', met_curr, met_alt_map,
        current_transcript='NM_000245.4', gene_symbol='MET'
    ) == []

    # 2. MET Exon 10 skipping (JG Ex9->Ex11): Trigger (b1) fires on NM_001127500.3 only
    pos_ex10 = 116761999
    row_met_ex10_skip = _make_sai2_row('chr7', pos_ex10, 'A', 'G', '+', summary='0.62', overrides={
        53: '0.62', 56: '0.01', 59: '0.63',
        62: str(116760151 - pos_ex10), 65: str(116764999 - pos_ex10),
    })
    res_met_skip = md_utilities.find_spliceai2_alt_transcripts(
        row_met_ex10_skip, pos_ex10, 'A', 'G', '+', met_curr, met_alt_map,
        current_transcript='NM_000245.4', gene_symbol='MET'
    )
    assert [r['refseq'] for r in res_met_skip] == ['NM_001127500.3']
    assert 'Exon 10 skipping' in res_met_skip[0]['summary']
    assert '-195 bp' in res_met_skip[0]['summary']

    # 3. MET Trigger (b4): JL(Ex9->Ex10) >= 0.25 (shared Ex10.c3, differing Ex10.c5 on NM_001127500.3)
    row_met_ex9_10_jl = _make_sai2_row('chr7', pos_ex10, 'A', 'G', '+', summary='0.70', overrides={
        68: '0.70', 71: '0.95', 74: '0.25',
        77: str(116760151 - pos_ex10), 80: str(116761999 - pos_ex10),
    })
    res_met_b4 = md_utilities.find_spliceai2_alt_transcripts(
        row_met_ex9_10_jl, pos_ex10, 'A', 'G', '+', met_curr, met_alt_map,
        current_transcript='NM_000245.4', gene_symbol='MET'
    )
    assert [r['refseq'] for r in res_met_b4] == ['NM_001127500.3']
    assert 'Exon 9->10' in res_met_b4[0]['summary']
    assert 'Exon 10' in res_met_b4[0]['summary']

    # 4. USH2A minus-strand short (NM_007123.5, terminal Ex21 c5=None) vs long (NM_206933.4, internal Ex21 c5->Ex22 c3)
    ush2a_short = {
        'tx_start': 20000,
        'tx_end': 50100,
        'exons': [
            {'num': 5, 'start': 50000, 'end': 50100},
            {'num': 20, 'start': 30000, 'end': 30150},
            {'num': 21, 'start': 20000, 'end': 20200},  # terminal on '-' -> c3=20201, c5=None
        ]
    }
    ush2a_long = {
        'tx_start': 5000,
        'tx_end': 50100,
        'exons': [
            {'num': 5, 'start': 50000, 'end': 50100},
            {'num': 20, 'start': 30000, 'end': 30150},
            {'num': 21, 'start': 20000, 'end': 20200},  # internal on '-' -> c3=20201, c5=19999
            {'num': 22, 'start': 15000, 'end': 15180},  # c3=15181, c5=14999
            {'num': 50, 'start': 5000, 'end': 5150},    # c3=5151, c5=None
        ]
    }
    # 4a. Exon 21 5'ss DL + JL(Ex21->Ex22) on '-' strand -> Trigger (a) & (b3) fire on NM_206933.4
    pos_u21_don = 19999
    row_u21_don = _make_sai2_row('chr1', pos_u21_don, 'C', 'T', '-', summary='0.88', overrides={
        17: '0.88', 20: '0.95', 23: '0.07', 26: '0',
        68: '0.82', 71: '0.94', 74: '0.12', 77: '0', 80: str(15181 - pos_u21_don),
    })
    res_u21 = md_utilities.find_spliceai2_alt_transcripts(
        row_u21_don, pos_u21_don, 'C', 'T', '-', ush2a_short, {'NM_206933.4': ush2a_long},
        current_transcript='NM_007123.5', gene_symbol='USH2A',
        transcript_road_signs={'NM_206933.4': {'mane_select': True, 'mane_plus_clinical': False, 'refseq_select': True}}
    )
    assert len(res_u21) == 1
    assert res_u21[0]['refseq'] == 'NM_206933.4'
    assert res_u21[0]['maneSelect'] is True
    assert res_u21[0]['maxDelta'] == '0.88'
    assert 'Exon 21' in res_u21[0]['summary']

    # 4b. USH2A Trigger (b4): JL(Ex20->Ex21) >= 0.25 (terminal Ex21 (20201, None) vs internal Ex21 (20201, 19999))
    pos_u21_acc = 20201
    row_u20_21_jl = _make_sai2_row('chr1', pos_u21_acc, 'T', 'C', '-', summary='0.74', overrides={
        68: '0.74', 71: '0.92', 74: '0.18',
        77: str(29999 - pos_u21_acc), 80: '0',
    })
    res_u_b4 = md_utilities.find_spliceai2_alt_transcripts(
        row_u20_21_jl, pos_u21_acc, 'T', 'C', '-', ush2a_short, {'NM_206933.4': ush2a_long},
        current_transcript='NM_007123.5', gene_symbol='USH2A'
    )
    assert [r['refseq'] for r in res_u_b4] == ['NM_206933.4']
    assert 'Exon 20->21' in res_u_b4[0]['summary']

    # 4c. Out-of-bounds Exon 50 AL on short -> Trigger (a) fires on NM_206933.4
    pos_u50 = 5151
    row_u50 = _make_sai2_row('chr1', pos_u50, 'T', 'G', '-', summary='0.65', overrides={
        41: '0.65', 44: '0.90', 47: '0.25', 50: '0',
    })
    res_u50 = md_utilities.find_spliceai2_alt_transcripts(
        row_u50, pos_u50, 'T', 'G', '-', ush2a_short, {'NM_206933.4': ush2a_long},
        current_transcript='NM_007123.5', gene_symbol='USH2A'
    )
    assert [r['refseq'] for r in res_u50] == ['NM_206933.4']
    assert "Exon 50 3'ss" in res_u50[0]['summary']

    # 4d. Variant at shared Exon 5->Exon 20 on short vs long -> ZERO alert
    pos_u5 = 49999
    row_u5 = _make_sai2_row('chr1', pos_u5, 'C', 'A', '-', summary='0.80', overrides={
        17: '0.80', 20: '0.95', 23: '0.15', 26: '0',
        68: '0.78', 71: '0.94', 74: '0.16', 77: '0', 80: str(30151 - pos_u5),
    })
    assert md_utilities.find_spliceai2_alt_transcripts(
        row_u5, pos_u5, 'C', 'A', '-', ush2a_short, {'NM_206933.4': ush2a_long},
        current_transcript='NM_007123.5', gene_symbol='USH2A'
    ) == []

    # 5. Cassette-exon skipping & reverse (b1 & b3) + strict 0.24 vs 0.25 boundary
    tx_no_ex2 = {
        'tx_start': 1000, 'tx_end': 5100,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},
            {'num': 2, 'start': 5000, 'end': 5100},
        ]
    }
    tx_with_ex2 = {
        'tx_start': 1000, 'tx_end': 5100,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},
            {'num': 2, 'start': 3000, 'end': 3099},
            {'num': 3, 'start': 5000, 'end': 5100},
        ]
    }
    pos_cas = 3000
    # 0.24 stays silent; 0.25 triggers (even with low 1D summary)
    row_cas_024 = _make_sai2_row('chr2', pos_cas, 'A', 'G', '+', summary='0.10', overrides={
        53: '0.24', 56: '0.01', 59: '0.25',
        62: str(1101 - pos_cas), 65: str(4999 - pos_cas),
    })
    assert md_utilities.find_spliceai2_alt_transcripts(
        row_cas_024, pos_cas, 'A', 'G', '+', tx_no_ex2, {'NM_000100.1': tx_with_ex2},
        current_transcript='NM_000101.1'
    ) == []

    row_cas_025 = _make_sai2_row('chr2', pos_cas, 'A', 'G', '+', summary='0.10', overrides={
        53: '0.25', 56: '0.01', 59: '0.26',
        62: str(1101 - pos_cas), 65: str(4999 - pos_cas),
    })
    # Forward: NM_curr lacks cassette Ex2, NM_alt has Ex2 -> (b1) skipping on NM_alt
    res_cas_fwd = md_utilities.find_spliceai2_alt_transcripts(
        row_cas_025, pos_cas, 'A', 'G', '+', tx_no_ex2, {'NM_000100.1': tx_with_ex2},
        current_transcript='NM_000101.1'
    )
    assert [r['refseq'] for r in res_cas_fwd] == ['NM_000100.1']
    assert 'Exon 2 skipping' in res_cas_fwd[0]['summary']
    # Reverse: NM_curr has cassette Ex2, NM_alt lacks Ex2 -> (b3) canonical adjacent Ex1->Ex2 on NM_alt
    res_cas_rev = md_utilities.find_spliceai2_alt_transcripts(
        row_cas_025, pos_cas, 'A', 'G', '+', tx_with_ex2, {'NM_000101.1': tx_no_ex2},
        current_transcript='NM_000100.1'
    )
    assert [r['refseq'] for r in res_cas_rev] == ['NM_000101.1']
    assert 'Exon 1->2' in res_cas_rev[0]['summary']

    # 1D-only DL == 0.25 triggers via Trigger (a)
    row_1d_025 = _make_sai2_row('chr2', 3100, 'G', 'A', '+', summary='0.25', overrides={
        17: '0.25', 20: '0.80', 23: '0.55', 26: '0',
    })
    res_1d = md_utilities.find_spliceai2_alt_transcripts(
        row_1d_025, 3100, 'G', 'A', '+', tx_no_ex2, {'NM_000100.1': tx_with_ex2},
        current_transcript='NM_000101.1'
    )
    assert [r['refseq'] for r in res_1d] == ['NM_000100.1']
    assert "Exon 2 5'ss" in res_1d[0]['summary']

    # 6. Geometry deduplication, strict priority ranking, cap at 5, and otherIds / road_signs guards
    def make_alt_cassette(ex2_end):
        return {
            'tx_start': 1000, 'tx_end': 5100,
            'exons': [
                {'num': 1, 'start': 1000, 'end': 1100},
                {'num': 2, 'start': 3000, 'end': ex2_end},
                {'num': 3, 'start': 5000, 'end': 5100},
            ]
        }

    alt_7 = {
        'NM_000200.2': make_alt_cassette(3099),  # same local geom as .3 -> deduplicated out
        'NM_000200.3': make_alt_cassette(3099),  # newer version wins identical geom (RefSeq Select)
        'NM_000201.1': make_alt_cassette(3105),  # MANE Select (rank 1)
        'NM_000202.1': make_alt_cassette(3111),  # MANE Plus Clinical (rank 2)
        'NM_000203.1': make_alt_cassette(3117),  # MD canonical (rank 3)
        'NM_000204.5': make_alt_cassette(3123),  # plain v5 (rank 5)
        'NM_000205.1': make_alt_cassette(3129),  # plain v1 (capped out at max_transcripts=5)
    }
    road_signs = {
        'NM_000201.1': {'mane_select': True, 'mane_plus_clinical': False, 'refseq_select': False},
        'NM_000202.1': {'mane_select': False, 'mane_plus_clinical': True, 'refseq_select': False},
        'NM_000200.3': {'mane_select': False, 'mane_plus_clinical': False, 'refseq_select': True},
    }
    other_ids_mix = [
        {'feature_id': 555, 'gene_symbol': 'MYGENE', 'refseq': 'NM_000201.1', 'c_name': '100A>G', 'canonical': False, 'strand': '+'},
        {'feature_id': 999, 'gene_symbol': 'OTHERGENE', 'refseq': 'NM_000202.1', 'c_name': '200A>G', 'canonical': True, 'strand': '-'},
    ]
    res_rank = md_utilities.find_spliceai2_alt_transcripts(
        row_cas_025, pos_cas, 'A', 'G', '+', tx_no_ex2, alt_7,
        current_transcript='NM_000101.1', gene_symbol='MYGENE',
        transcript_road_signs=road_signs, other_ids=other_ids_mix,
        md_canonical_refseqs={'NM_000203.1'}
    )
    assert len(res_rank) == 5
    assert [r['refseq'] for r in res_rank] == [
        'NM_000201.1',  # MANE Select
        'NM_000202.1',  # MANE Plus Clinical
        'NM_000203.1',  # MD canonical
        'NM_000200.3',  # RefSeq Select (beat NM_000200.2 on same geom)
        'NM_000204.5',  # newer version beat NM_000205.1
    ]
    assert res_rank[0]['inDb'] is True
    assert res_rank[0]['featureId'] == 555
    assert res_rank[0]['cName'] == '100A>G'
    # Opposite-gene otherIds entry must NOT leak into NM_000202.1
    assert res_rank[1]['inDb'] is False
    assert res_rank[1]['featureId'] is None
    assert res_rank[1]['isCanonical'] is False
    assert res_rank[2]['isCanonical'] is True

    # Error dict in transcript_road_signs must be handled safely without raising
    res_err_rs = md_utilities.find_spliceai2_alt_transcripts(
        row_cas_025, pos_cas, 'A', 'G', '+', tx_no_ex2, {'NM_000201.1': make_alt_cassette(3105)},
        current_transcript='NM_000101.1', gene_symbol='MYGENE',
        transcript_road_signs={'error': 'IOError w/ vv file'}
    )
    assert len(res_err_rs) == 1
    assert res_err_rs[0]['maneSelect'] is False

    # 7. Trigger (b2): cryptic 3'ss shift on differing alt exon fires, while shift on shared exon stays silent
    pos_b2 = 116761981  # +18 bp extension of Exon 10 3'ss (c3=116761999 -> 116761981)
    row_b2 = _make_sai2_row('chr7', pos_b2, 'A', 'G', '+', summary='0.48', overrides={
        53: '0.48', 56: '0.01', 59: '0.49',
        62: str(116760151 - pos_b2), 65: '0',
    })
    res_b2 = md_utilities.find_spliceai2_alt_transcripts(
        row_b2, pos_b2, 'A', 'G', '+', met_curr, met_alt_map,
        current_transcript='NM_000245.4', gene_symbol='MET'
    )
    assert [r['refseq'] for r in res_b2] == ['NM_001127500.3']
    assert "Exon 10 3'ss shift (+18 bp, in-frame; JG +0.48)" in res_b2[0]['summary']

    # Verify psycopg2.extras.DictRow-like object (list subclass, not dict subclass) works in both helpers
    class FakeDictRow(list):
        def __init__(self, data):
            super(FakeDictRow, self).__init__(data.values())
            self._map = dict(data)

        def __contains__(self, key):
            return key in self._map

        def __getitem__(self, key):
            if isinstance(key, str):
                return self._map[key]
            return super(FakeDictRow, self).__getitem__(key)

    fake_row = FakeDictRow({
        'feature_id': 777, 'gene_symbol': 'MYGENE', 'refseq': 'NM_000201.1',
        'c_name': '100A>G', 'canonical': True, 'strand': '+'
    })
    res_dictrow = md_utilities.find_spliceai2_alt_transcripts(
        row_cas_025, pos_cas, 'A', 'G', '+', tx_no_ex2, {'NM_000201.1': make_alt_cassette(3105)},
        current_transcript='NM_000101.1', gene_symbol='MYGENE',
        other_ids=[fake_row]
    )
    assert res_dictrow[0]['inDb'] is True
    assert res_dictrow[0]['featureId'] == 777
    assert res_dictrow[0]['isCanonical'] is True
    opp_dr = md_utilities.build_spliceai2_antisense_info(
        _make_sai2_row('chr1', 100, 'A', 'G', '+', summary='0.50'), '1-100-A-G', [fake_row]
    )
    assert len(opp_dr['mdVariants']) == 1
    assert opp_dr['mdVariants'][0]['feature_id'] == 777


def test_parse_spliceai2_record_rules_p0_p1_audit():
    # Case 1: MET:c.-14-17T>A (7-116699054-T-A) - 3 clean outcomes, single deduplicated Exon 2 ext box,
    # order-independent 4-lock partner echo suppression, no orphan JL, all raw slots intact in full6
    vv_met_c14 = {
        'tx_start': 116672196,
        'tx_end': 116710150,
        'exons': [
            {'num': 1, 'start': 116672196, 'end': 116672500},
            {'num': 2, 'start': 116699071, 'end': 116700284},
            {'num': 3, 'start': 116710000, 'end': 116710150},
        ]
    }
    pos_c1 = 116699054
    # Put non-RefSeq partner echo at rank 0 (higher delta than NM_curr primary at rank 1) to verify order-independence
    row_c1 = _make_sai2_row('chr7', pos_c1, 'T', 'A', '+', summary='0.72', overrides={
        29: '0.68', 32: '0.02', 35: '0.70', 38: '1',                         # AG +0.68 at Ex2 cryptic 3'ss (116699055)
        41: '0.72', 44: '0.88', 47: '0.16', 50: str(116699070 - pos_c1),     # AL -0.72 at Ex2 canonical c3 (116699070)
        53: '0.70', 56: '0.05', 59: '0.75', 62: str(116680000 - pos_c1), 65: '1',  # JG[0] echo alt-Ex1 -> Ex2 +15 bp
        54: '0.65', 57: '0.01', 60: '0.66', 63: str(116672501 - pos_c1), 66: '1',  # JG[1] primary Ex1 c5 -> Ex2 +15 bp
        55: '0.22', 58: '0.00', 61: '0.22', 64: str(116672521 - pos_c1), 67: '1',  # JG[2] Ex1 +20 bp -> Ex2 +15 bp
        68: '0.72', 71: '0.85', 74: '0.13', 77: str(116672501 - pos_c1), 80: str(116699070 - pos_c1),  # JL[0] canonical
        69: '0.32', 72: '0.35', 75: '0.03', 78: str(116680000 - pos_c1), 81: str(116699070 - pos_c1),  # JL[1] echo loss
    })
    res_c1 = md_utilities.parse_spliceai2_record(
        row_c1, pos_c1, 'T', 'A', '+', vv_met_c14, 'NM_000245.4', 'c.-14-17T>A'
    )
    assert res_c1 is not None
    assert [o['id'] for o in res_c1['outcomes']] == ['o1', 'o2', 'l1']
    assert res_c1['outcomes'][0]['feat'] == "Cryptic 3'ss (Exon 2, +15 bp):"
    assert res_c1['outcomes'][1]['feat'] == "Dual cryptic 5'ss/3'ss (Exon 1->Exon 2):"
    assert res_c1['outcomes'][2]['feat'] == 'Canonical loss (Exon 1->Exon 2):'
    ex2_c1 = [e for e in res_c1['exons'] if e['num'] == 2][0]
    assert len(ex2_c1['exts']) == 1
    assert ex2_c1['exts'][0]['oid'] == 'o1,o2'
    assert ex2_c1['exts'][0]['bp'] == 15
    assert ex2_c1['exts'][0]['score'] == 0.66
    assert 'oids' not in ex2_c1['exts'][0]
    # All raw JG and JL slots remain intact in full6
    assert res_c1['full6'][4]['ranks'][0]['delta'] == '+0.70'
    assert res_c1['full6'][4]['ranks'][1]['delta'] == '+0.65'
    assert res_c1['full6'][4]['ranks'][2]['delta'] == '+0.22'
    assert res_c1['full6'][5]['ranks'][0]['delta'] == '-0.72'
    assert res_c1['full6'][5]['ranks'][1]['delta'] == '-0.32'

    # Case 2: Giant-intron (>32.7 kb) counterexample where -3254->+1 is NOT suppressed
    vv_giant = {
        'tx_start': 1000,
        'tx_end': 60500,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},
            {'num': 2, 'start': 50071, 'end': 50500},
        ]
    }
    pos_c2 = 50054
    row_c2 = _make_sai2_row('chr7', pos_c2, 'T', 'A', '+', summary='0.60', overrides={
        29: '0.60', 32: '0.02', 35: '0.62', 38: '1',                         # AG +0.60 at 50055 (+15 bp Ex2 3'ss)
        53: '0.55', 56: '0.04', 59: '0.59', 62: '-3254', 65: '1',            # -3254 -> +1 (no Ex1 coverage in 32.7 kb)
        68: '0.40', 71: '0.45', 74: '0.05', 77: '-3254', 80: str(50070 - pos_c2),
    })
    res_c2 = md_utilities.parse_spliceai2_record(
        row_c2, pos_c2, 'T', 'A', '+', vv_giant, 'NM_000245.4', 'c.-14-17T>A'
    )
    assert res_c2['outcomes'][0]['feat'] == "Novel 5'ss to Exon 2 (+15 bp 3'ss):"
    assert '+15 bp at Exon 2 3\'ss' in res_c2['outcomes'][0]['desc']
    ex2_c2 = [e for e in res_c2['exons'] if e['num'] == 2][0]
    assert len(ex2_c2['exts']) == 1 and ex2_c2['exts'][0]['bp'] == 15

    # Case 3: MET:c.-15+3300A>G secondary -4->+19872 (Novel 3'ss from Cryptic exon) + dual match_1d_site (DG/AG)
    vv_pe_sec = {
        'tx_start': 116672196,
        'tx_end': 116710150,
        'exons': [
            {'num': 1, 'start': 116672196, 'end': 116672500},
            {'num': 2, 'start': 116700000, 'end': 116700150},
        ]
    }
    pos_c3 = 116675800
    row_c3 = _make_sai2_row('chr7', pos_c3, 'A', 'G', '+', summary='0.28', overrides={
        5: '0.26', 8: '0.01', 11: '0.27', 14: '-4',                          # DG +0.26 at PE 5'ss (116675796)
        29: '0.18', 32: '0.00', 35: '0.18', 38: '-101',                      # AG +0.18 at PE 3'ss (116675699)
        53: '0.28', 56: '0.00', 59: '0.28', 62: '-4', 65: str(116699999 - pos_c3),
        54: '0.16', 57: '0.00', 60: '0.16', 63: str(116672501 - pos_c3), 66: '-101',
        55: '0.14', 58: '0.00', 61: '0.14', 64: '-4', 67: '19872',           # PE 5'ss -> unannotated intronic 3'ss
    })
    res_c3 = md_utilities.parse_spliceai2_record(
        row_c3, pos_c3, 'A', 'G', '+', vv_pe_sec, 'NM_000245.4', 'c.-15+3300A>G'
    )
    assert res_c3['outcomes'][0]['feat'] == 'Cryptic exon (Exon 1-Exon 2):'
    assert res_c3['outcomes'][0]['sDelta'] == '+0.26'
    assert res_c3['outcomes'][0]['sSub'] == '(DG, -4 bp; AG +0.18, -101 bp)'
    assert res_c3['outcomes'][0]['sLines'] == [
        {'delta': '+0.26', 'color': '#FF6020', 'sub': '(DG, -4 bp)'},
        {'delta': '+0.18', 'color': '#FFA020', 'sub': '(AG, -101 bp)'},
    ]
    assert res_c3['outcomes'][0]['jLines'] == [
        {'delta': '+0.28', 'color': '#FF6020', 'sub': '(from 0.00 to 0.28, PE->Ex2)'},
        {'delta': '+0.16', 'color': '#FFA020', 'sub': '(from 0.00 to 0.16, Ex1->PE)'},
    ]
    assert res_c3['outcomes'][1]['feat'] == "Novel 3'ss from Cryptic exon (-4->+19872):"
    assert "Cryptic exon 5'ss to unannotated intronic 3'ss" in res_c3['outcomes'][1]['desc']

    # Case 4: Short-intron (100 bp) in_bounds order + >300 bp intra-exonic truncation + exitron + boundary ins
    vv_short = {
        'tx_start': 1000,
        'tx_end': 2700,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},
            {'num': 2, 'start': 1201, 'end': 2500},
            {'num': 3, 'start': 2601, 'end': 2700},
        ]
    }
    # 1250 is 149 bp from Ex1 c5=1101 (out-of-bounds) vs 1251 bp from Ex2 c5=2501 (valid intra-exonic truncation)
    assert md_utilities._find_spliceai2_exon_site(
        1250,
        [
            {'start': 1000, 'end': 1100, 'c3': None, 'c5': 1101},
            {'start': 1201, 'end': 2500, 'c3': 1200, 'c5': 2501},
            {'start': 2601, 'end': 2700, 'c3': 2600, 'c5': None},
        ],
        '+', 1000, 2700, 'don'
    ) == (1, -1251)

    pos_c4 = 1500
    row_c4 = _make_sai2_row('chr4', pos_c4, 'A', 'G', '+', summary='0.60', overrides={
        53: '0.60', 56: '0.01', 59: '0.61', 62: str(1250 - pos_c4), 65: str(2600 - pos_c4),  # >300 bp truncation
        54: '0.35', 57: '0.00', 60: '0.35', 63: '0', 66: '300',                              # exitron 1500..1800 (-301 bp)
    })
    res_c4 = md_utilities.parse_spliceai2_record(
        row_c4, pos_c4, 'A', 'G', '+', vv_short, 'NM_000444.1'
    )
    assert res_c4['outcomes'][0]['feat'] == "Cryptic 5'ss (Exon 2, -1251 bp):"
    assert res_c4['outcomes'][1]['feat'] == 'Internal exon deletion (Exon 2):'
    assert res_c4['plotData']['outcomes'][1]['optLabel'] == 'Exon 2 internal deletion (-301 bp, frameshift)'
    assert '-301 bp intra-exonic splicing within Exon 2' in res_c4['outcomes'][1]['desc']
    ex2_c4 = [e for e in res_c4['exons'] if e['num'] == 2][0]
    assert 'altScale' not in ex2_c4
    assert any(t['start'] == 1500 and t['end'] == 1800 and t['bp'] == -301 for t in ex2_c4['truncs'])
    assert any(t['start'] == 1250 and t['end'] == 2500 and t['bp'] == -1251 for t in ex2_c4['truncs'])
    # Boundary insertion at seg_lo (pe_start / ext_start) adjusts mrna_bp
    assert md_utilities._vcf_indel_seg_adj(100, 'G', 'GTT', 101, 120) == 2

    # Case 5: Retained non-canonical JL (>=0.25) emits WT + lostGhost arcs and binds sites1D oids
    vv_nc_jl = {
        'tx_start': 1000,
        'tx_end': 3100,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},
            {'num': 2, 'start': 2000, 'end': 2100},
            {'num': 3, 'start': 3000, 'end': 3100},
        ]
    }
    pos_c5 = 1101
    row_c5 = _make_sai2_row('chr5', pos_c5, 'G', 'A', '+', summary='0.40', overrides={
        17: '0.40', 20: '0.80', 23: '0.40', 26: '0',                         # DL at Ex1 c5 (1101)
        69: '0.39', 72: '0.40', 75: '0.01', 78: '0', 81: str(2999 - pos_c5), # k=1 non-canon Ex1->Ex3 JL >= 0.25
    })
    res_c5 = md_utilities.parse_spliceai2_record(
        row_c5, pos_c5, 'G', 'A', '+', vv_nc_jl, 'NM_000555.1'
    )
    assert [o['id'] for o in res_c5['outcomes']] == ['l1']
    assert res_c5['outcomes'][0]['feat'] == 'Non-canonical junction loss (Exon 1->Exon 3):'
    assert any(
        j['d'] == 1101 and j['a'] == 2999 and j['oid'] == 'l1' and abs(j['score'] - 0.40) < 1e-6
        for j in res_c5['refJxns']
    )
    assert any(
        j['d'] == 1101 and j['a'] == 2999 and j['oid'] == 'l1' and j.get('lostGhost') is True
        and j['col'] == '#94a3b8' and abs(j['score'] - 0.01) < 1e-6
        for j in res_c5['altJxns']
    )
    assert res_c5['plotData']['minDelta'] == 0.10
    s_c5 = [s for s in res_c5['sites1D'] if s['type'] == 'don' and s['pos'] == 1101][0]
    assert 'l1' in s_c5['oids']

    # Case 6: find_spliceai2_alt_transcripts negative-sign JL ('Loss of ...') + strong 1D gain (DG >= 0.25)
    alt_tx_curr = {
        'tx_start': 1000, 'tx_end': 5100,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},
            {'num': 3, 'start': 5000, 'end': 5100},
        ]
    }
    alt_tx_cas = {
        'tx_start': 1000, 'tx_end': 5100,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},
            {'num': 2, 'start': 3000, 'end': 3099},
            {'num': 3, 'start': 5000, 'end': 5100},
        ]
    }
    # Negative-sign JL Ex1->Ex3 (-0.45) triggers 'Loss of Exon 2 skipping (JL -0.45)' + DG +0.35 at Ex2 c5 (3100)
    pos_c6 = 3100
    row_c6 = _make_sai2_row('chr6', pos_c6, 'A', 'G', '+', summary='0.45', overrides={
        5: '0.35', 8: '0.10', 11: '0.45', 14: '0',                           # strong DG +0.35 at Ex2 c5 (3100)
        68: '0.45', 71: '0.50', 74: '0.05', 77: str(1101 - pos_c6), 80: str(4999 - pos_c6),  # JL Ex1->Ex3
    })
    res_c6 = md_utilities.find_spliceai2_alt_transcripts(
        row_c6, pos_c6, 'A', 'G', '+', alt_tx_curr, {'NM_000600.1': alt_tx_cas},
        current_transcript='NM_000601.1'
    )
    assert len(res_c6) == 1
    assert 'Loss of Exon 2 skipping (JL -0.45)' in res_c6[0]['summary']
    assert "Matches canonical Exon 2 5'ss (DG +0.35)" in res_c6[0]['summary']

    # Negative-sign JL on Trigger (b2) shifted site prefixes 'Loss of '
    row_c6_b2 = _make_sai2_row('chr6', 3000, 'A', 'G', '+', summary='0.42', overrides={
        68: '0.42', 71: '0.50', 74: '0.08', 77: str(1101 - 3000), 80: '-18',  # shifted Ex2 3'ss (+17 bp) JL
    })
    res_c6_b2 = md_utilities.find_spliceai2_alt_transcripts(
        row_c6_b2, 3000, 'A', 'G', '+', alt_tx_curr, {'NM_000600.1': alt_tx_cas},
        current_transcript='NM_000601.1'
    )
    assert len(res_c6_b2) == 1
    assert "Loss of Exon 2 3'ss shift (+17 bp, frameshift; JL -0.42)" in res_c6_b2[0]['summary']

    # Intra-insertion 1D DG >= 0.25 must stay excluded
    row_c6_ins = _make_sai2_row('chr6', 3100, 'G', 'GGT', '+', summary='0.50', overrides={
        5: '0.50', 8: '0.0', 11: '0.50', 14: '0',
    })
    assert md_utilities.find_spliceai2_alt_transcripts(
        row_c6_ins, 3100, 'G', 'GGT', '+', alt_tx_curr, {'NM_000600.1': alt_tx_cas},
        current_transcript='NM_000601.1'
    ) == []


def test_parse_spliceai2_record_biology_guided_extension_cap():
    # '+' strand transcript with 20 kb Intron 1 (Ex1 c5=1101, Ex2 c3=21100)
    vv_plus = {
        'tx_start': 1000,
        'tx_end': 25150,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},
            {'num': 2, 'start': 21101, 'end': 21250},
            {'num': 3, 'start': 25000, 'end': 25150},
        ]
    }
    tx_exons_plus = [
        {'num': 1, 'start': 1000, 'end': 1100, 'c3': None, 'c5': 1101},
        {'num': 2, 'start': 21101, 'end': 21250, 'c3': 21100, 'c5': 21251},
        {'num': 3, 'start': 25000, 'end': 25150, 'c3': 24999, 'c5': None},
    ]

    # Case 1 (+ strand): variant at last base of Exon 1 with DL=-0.39 on Ex1 c5 + Canonical loss + JG +650 bp
    pos_1p = 1100
    row_1p = _make_sai2_row('chr7', pos_1p, 'G', 'A', '+', summary='0.45', overrides={
        17: '0.39', 20: '0.92', 23: '0.53', 26: '1',                         # DL -0.39 at Ex1 c5 (1101)
        53: '0.42', 56: '0.01', 59: '0.43', 62: '651', 65: '20000',          # JG +650 bp ext (1751 -> 21100)
        68: '0.45', 71: '0.90', 74: '0.45', 77: '1', 80: '20000',            # Canonical loss Ex1->Ex2
    })
    res_1p = md_utilities.parse_spliceai2_record(
        row_1p, pos_1p, 'G', 'A', '+', vv_plus, 'NM_000701.1', 'c.101G>A'
    )
    assert res_1p['outcomes'][0]['feat'] == "Cryptic 5'ss (Exon 1, +650 bp):"
    assert '+650 bp exon extension' in res_1p['outcomes'][0]['desc']
    assert res_1p['outcomes'][0]['phase'] == 'not a multiple of 3 bp, frameshift if coding'
    ex1_1p = [e for e in res_1p['exons'] if e['num'] == 1][0]
    assert len(ex1_1p['exts']) == 1
    assert ex1_1p['exts'][0]['start'] == 1101 and ex1_1p['exts'][0]['end'] == 1750
    assert ex1_1p['exts'][0]['bp'] == 650
    assert res_1p['outcomes'][1]['feat'] == 'Canonical loss (Exon 1->Exon 2):'
    assert 'no coupled Top-3 2D junction gain' not in res_1p['outcomes'][1]['desc']

    # Case 1 (- strand symmetric): AL on Ex2 c3 + JG +540 bp extension
    vv_minus = {
        'tx_start': 1000,
        'tx_end': 25150,
        'exons': [
            {'num': 1, 'start': 25000, 'end': 25150},  # c5=24999
            {'num': 2, 'start': 4000, 'end': 4150},    # c3=4151, c5=3999
            {'num': 3, 'start': 1000, 'end': 1100},    # c3=1101
        ]
    }
    pos_1m = 4150
    row_1m = _make_sai2_row('chr3', pos_1m, 'C', 'T', '-', summary='0.52', overrides={
        41: '0.52', 44: '0.91', 47: '0.39', 50: '1',                         # AL -0.52 at Ex2 c3 (4151)
        53: '0.46', 56: '0.01', 59: '0.47', 62: str(24999 - pos_1m), 65: '541',  # JG +540 bp ext (24999 -> 4691)
        68: '0.50', 71: '0.90', 74: '0.40', 77: str(24999 - pos_1m), 80: '1',    # Canonical loss Ex1->Ex2
    })
    res_1m = md_utilities.parse_spliceai2_record(
        row_1m, pos_1m, 'C', 'T', '-', vv_minus, 'NM_000702.1', 'c.152G>A'
    )
    assert res_1m['outcomes'][0]['feat'] == "Cryptic 3'ss (Exon 2, +540 bp):"
    assert '+540 bp exon extension' in res_1m['outcomes'][0]['desc']
    assert res_1m['outcomes'][0]['phase'] == 'multiple of 3 bp, frame-preserving length; check PTC'
    ex2_1m = [e for e in res_1m['exons'] if e['num'] == 2][0]
    assert len(ex2_1m['exts']) == 1
    assert ex2_1m['exts'][0]['start'] == 4151 and ex2_1m['exts'][0]['end'] == 4690
    assert ex2_1m['exts'][0]['bp'] == 540

    # Case 2: same +650 bp JG without DL/AL and without Canonical loss -> default 300 bp cap keeps Novel 5'ss
    pos_2 = 1750
    row_2 = _make_sai2_row('chr7', pos_2, 'A', 'G', '+', summary='0.42', overrides={
        53: '0.42', 56: '0.01', 59: '0.43', 62: '1', 65: str(21100 - pos_2),
    })
    res_2 = md_utilities.parse_spliceai2_record(
        row_2, pos_2, 'A', 'G', '+', vv_plus, 'NM_000701.1', 'c.101+650A>G'
    )
    assert res_2['outcomes'][0]['feat'] == "Novel 5'ss to Exon 2:"
    ex1_2 = [e for e in res_2['exons'] if e['num'] == 1][0]
    assert 'exts' not in ex1_2

    # Case 3: +1150 bp (>1000 bp) with DL=-0.45 exceeds 1000 bp cap -> stays Novel 5'ss to Exon 2
    pos_3 = 1100
    row_3 = _make_sai2_row('chr7', pos_3, 'G', 'A', '+', summary='0.45', overrides={
        17: '0.45', 20: '0.92', 23: '0.47', 26: '1',
        53: '0.41', 56: '0.01', 59: '0.42', 62: '1151', 65: '20000',
        68: '0.45', 71: '0.90', 74: '0.45', 77: '1', 80: '20000',
    })
    res_3 = md_utilities.parse_spliceai2_record(
        row_3, pos_3, 'G', 'A', '+', vv_plus, 'NM_000701.1', 'c.101G>A'
    )
    assert res_3['outcomes'][0]['feat'] == "Novel 5'ss to Exon 2:"
    ex1_3 = [e for e in res_3['exons'] if e['num'] == 1][0]
    assert 'exts' not in ex1_3

    # Case 4: deep intronic variant at +600 bp (>300 bp from both exons) with Canonical loss=-0.30, DL=0, AL=0
    pos_4 = 1700
    row_4 = _make_sai2_row('chr7', pos_4, 'A', 'G', '+', summary='0.40', overrides={
        53: '0.40', 56: '0.01', 59: '0.41', 62: '51', 65: str(21100 - pos_4),
        68: '0.30', 71: '0.85', 74: '0.55', 77: str(1101 - pos_4), 80: str(21100 - pos_4),
    })
    _, act1d_4, _, _, jloss_4 = md_utilities._decode_spliceai2_blocks(row_4, pos_4)
    assert md_utilities._get_spliceai2_abolished_anchors(
        tx_exons_plus, act1d_4, jloss_4, pos_4, pos_4
    ) == set()
    res_4 = md_utilities.parse_spliceai2_record(
        row_4, pos_4, 'A', 'G', '+', vv_plus, 'NM_000701.1', 'c.101+600A>G'
    )
    assert res_4['outcomes'][0]['feat'] == "Novel 5'ss to Exon 2:"
    ex1_4 = [e for e in res_4['exons'] if e['num'] == 1][0]
    assert 'exts' not in ex1_4

    # Case 5: exonic variant in Exon 1 with Canonical loss=-0.45, DL=0, AL=0 -> Condition 2 unlocks Ex1 c5 only
    pos_5 = 1050
    row_5 = _make_sai2_row('chr7', pos_5, 'C', 'T', '+', summary='0.45', overrides={
        53: '0.44', 56: '0.01', 59: '0.45', 62: str(1581 - pos_5), 65: str(21100 - pos_5),   # +480 bp on Ex1 c5
        54: '0.32', 57: '0.01', 60: '0.33', 63: str(1101 - pos_5), 66: str(20620 - pos_5),   # +480 bp on Ex2 c3
        68: '0.45', 71: '0.90', 74: '0.45', 77: str(1101 - pos_5), 80: str(21100 - pos_5),   # Canonical loss Ex1->Ex2
    })
    _, act1d_5, _, _, jloss_5 = md_utilities._decode_spliceai2_blocks(row_5, pos_5)
    abolished_5 = md_utilities._get_spliceai2_abolished_anchors(
        tx_exons_plus, act1d_5, jloss_5, pos_5, pos_5
    )
    assert abolished_5 == {('c5', 1101)}
    assert ('c3', 21100) not in abolished_5
    res_5 = md_utilities.parse_spliceai2_record(
        row_5, pos_5, 'C', 'T', '+', vv_plus, 'NM_000701.1', 'c.51C>T'
    )
    assert res_5['outcomes'][0]['feat'] == "Cryptic 5'ss (Exon 1, +480 bp):"
    ex1_5 = [e for e in res_5['exons'] if e['num'] == 1][0]
    assert len(ex1_5['exts']) == 1 and ex1_5['exts'][0]['bp'] == 480
    # Ex2 c3 (20 kb away) stays capped at 300 bp -> Novel 3'ss from Exon 1
    assert res_5['outcomes'][1]['feat'] == "Novel 3'ss from Exon 1:"
    ex2_5 = [e for e in res_5['exons'] if e['num'] == 2][0]
    assert 'exts' not in ex2_5

    # Verify Rule 4 1D-only fallback and find_spliceai2_alt_transcripts inherit abolished_anchors wiring
    row_r4 = _make_sai2_row('chr7', 1100, 'G', 'A', '+', summary='0.40', overrides={
        5: '0.40', 8: '0.01', 11: '0.41', 14: '481',                           # DG at +480 bp (1581)
        17: '0.35', 20: '0.90', 23: '0.55', 26: '1',                           # DL at Ex1 c5 (1101)
    })
    res_r4 = md_utilities.parse_spliceai2_record(
        row_r4, 1100, 'G', 'A', '+', vv_plus, 'NM_000701.1', 'c.101G>A'
    )
    assert "(Exon 1 5'ss, +480 bp)" in res_r4['outcomes'][0]['desc']

    curr_tx = {
        'tx_start': 1000, 'tx_end': 25150,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},
            {'num': 2, 'start': 21101, 'end': 21250},
        ]
    }
    alt_tx_ext = {
        'tx_start': 1000, 'tx_end': 25150,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},
            {'num': 2, 'start': 5000, 'end': 5150},     # cassette exon with c5=5151
            {'num': 3, 'start': 21101, 'end': 21250},
        ]
    }
    row_alt_ext = _make_sai2_row('chr7', 5150, 'G', 'A', '+', summary='0.42', overrides={
        17: '0.40', 20: '0.90', 23: '0.50', 26: '1',                           # DL at alt Ex2 c5 (5151)
        53: '0.42', 56: '0.01', 59: '0.43', 62: '481', 65: str(21100 - 5150),  # +480 bp Ex2 ext
    })
    res_alt_ext = md_utilities.find_spliceai2_alt_transcripts(
        row_alt_ext, 5150, 'G', 'A', '+', curr_tx, {'NM_000709.1': alt_tx_ext},
        current_transcript='NM_000701.1'
    )
    assert len(res_alt_ext) == 1
    assert "Exon 2 5'ss shift (+480 bp, in-frame; JG +0.42)" in res_alt_ext[0]['summary']


def test_parse_spliceai2_record_scientific_calibration():
    # '+' strand 3-exon gene: Ex1 (1000..1100, c5=1101), Ex2 (2000..2119, c3=1999, c5=2120), Ex3 (3000..3100, c3=2999)
    vv_tx = {
        'tx_start': 1000,
        'tx_end': 3100,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},
            {'num': 2, 'start': 2000, 'end': 2119},
            {'num': 3, 'start': 3000, 'end': 3100},
        ]
    }
    tx_exons = [
        {'num': 1, 'start': 1000, 'end': 1100, 'c3': None, 'c5': 1101},
        {'num': 2, 'start': 2000, 'end': 2119, 'c3': 1999, 'c5': 2120},
        {'num': 3, 'start': 3000, 'end': 3100, 'c3': 2999, 'c5': None},
    ]

    # (a) Option 1A: always Cryptic/cryptic; basal WT flag ONLY when ref >= 0.40
    # WT = 0.15 -> stays Cryptic without basal tag
    row_wt15 = _make_sai2_row('chr1', 1101, 'G', 'A', '+', summary='0.40', overrides={
        53: '0.40', 56: '0.15', 59: '0.55', 62: '15', 65: str(1999 - 1101),  # Ex1 +15 bp cryptic 5'ss
    })
    res_wt15 = md_utilities.parse_spliceai2_record(row_wt15, 1101, 'G', 'A', '+', vv_tx, 'NM_000800.1')
    assert res_wt15['outcomes'][0]['feat'] == "Cryptic 5'ss (Exon 1, +15 bp):"
    assert "cryptic 5'ss" in res_wt15['outcomes'][0]['optLabel']
    assert 'Alternative' not in res_wt15['outcomes'][0]['feat']
    assert 'basal WT usage' not in res_wt15['outcomes'][0]['desc']

    # WT = 0.45 on cryptic 3'ss -> Cryptic + ', basal WT usage'
    row_wt45_3ss = _make_sai2_row('chr1', 1999, 'G', 'A', '+', summary='0.40', overrides={
        53: '0.40', 56: '0.45', 59: '0.85', 62: str(1101 - 1999), 65: '-12',  # Ex2 +12 bp cryptic 3'ss
    })
    res_wt45_3ss = md_utilities.parse_spliceai2_record(row_wt45_3ss, 1999, 'G', 'A', '+', vv_tx, 'NM_000800.1')
    assert res_wt45_3ss['outcomes'][0]['feat'] == "Cryptic 3'ss (Exon 2, +12 bp):"
    assert res_wt45_3ss['outcomes'][0]['desc'].endswith(', basal WT usage')

    # WT = 0.42 on dual cryptic 5'ss/3'ss -> adds ', basal WT usage'
    row_wt42_dual = _make_sai2_row('chr1', 1101, 'G', 'A', '+', summary='0.35', overrides={
        53: '0.35', 56: '0.42', 59: '0.77', 62: '9', 65: str(1987 - 1101),
    })
    res_wt42_dual = md_utilities.parse_spliceai2_record(row_wt42_dual, 1101, 'G', 'A', '+', vv_tx, 'NM_000800.1')
    assert res_wt42_dual['outcomes'][0]['feat'] == "Dual cryptic 5'ss/3'ss (Exon 1->Exon 2):"
    assert res_wt42_dual['outcomes'][0]['desc'].endswith(', basal WT usage')

    # WT = 0.45 on Exon 2 skipping -> adds ', basal WT skipping' (PEX1 Fig. 4h cassette exon)
    row_wt45_skip = _make_sai2_row('chr1', 2120, 'G', 'A', '+', summary='0.40', overrides={
        53: '0.40', 56: '0.45', 59: '0.85', 62: str(1101 - 2120), 65: str(2999 - 2120),
    })
    res_wt45_skip = md_utilities.parse_spliceai2_record(row_wt45_skip, 2120, 'G', 'A', '+', vv_tx, 'NM_000800.1')
    assert res_wt45_skip['outcomes'][0]['feat'] == 'Exon 2 skipping:'
    assert res_wt45_skip['outcomes'][0]['desc'].endswith(', basal WT skipping')

    # (b) Uniform >= 0.10 standalone admission (Rules 2, 3, 4, abolished anchors) while Rule 1 keeps 0.05 secondary leg
    # Rule 2 JG delta=0.08 rejected from outcomes but kept in full6
    row_r2_low = _make_sai2_row('chr1', 1101, 'G', 'A', '+', summary='0.08', overrides={
        53: '0.08', 56: '0.01', 59: '0.09', 62: '15', 65: str(1999 - 1101),
    })
    res_r2_low = md_utilities.parse_spliceai2_record(row_r2_low, 1101, 'G', 'A', '+', vv_tx, 'NM_000800.1')
    assert res_r2_low['outcomes'] == []
    assert res_r2_low['full6'][4]['ranks'][0]['delta'] == '+0.08'

    # Rule 3 canonical JL delta=0.08 rejected from outcomes but kept in full6; delta=0.10 admitted with Top-3 wording
    row_r3_low = _make_sai2_row('chr1', 1101, 'G', 'A', '+', summary='0.08', overrides={
        68: '0.08', 71: '0.90', 74: '0.82', 77: '0', 80: str(1999 - 1101),
    })
    res_r3_low = md_utilities.parse_spliceai2_record(row_r3_low, 1101, 'G', 'A', '+', vv_tx, 'NM_000800.1')
    assert res_r3_low['outcomes'] == []
    assert res_r3_low['full6'][5]['ranks'][0]['delta'] == '-0.08'

    row_r3_ok = _make_sai2_row('chr1', 2120, 'G', 'A', '+', summary='0.10', overrides={
        17: '0.12', 20: '0.90', 23: '0.78', 26: '0',
        68: '0.10', 71: '0.90', 74: '0.80', 77: '0', 80: str(2999 - 2120),
    })
    res_r3_ok = md_utilities.parse_spliceai2_record(row_r3_ok, 2120, 'G', 'A', '+', vv_tx, 'NM_000800.1')
    assert len(res_r3_ok['outcomes']) == 1
    assert 'no coupled Top-3 2D junction gain >= 0.10 within +/-32.7 kb' in res_r3_ok['outcomes'][0]['desc']

    # Rule 4 1D-only DG delta=0.09 rejected; delta=0.10 admitted with Top-3 wording + intra-insertion note
    row_r4_low = _make_sai2_row('chr1', 1500, 'A', 'G', '+', summary='0.09', overrides={
        5: '0.09', 8: '0.00', 11: '0.09', 14: '0',
    })
    res_r4_low = md_utilities.parse_spliceai2_record(row_r4_low, 1500, 'A', 'G', '+', vv_tx, 'NM_000800.1')
    assert res_r4_low['outcomes'] == []
    assert res_r4_low['full6'][0]['ranks'][0]['delta'] == '+0.09'

    row_r4_ins = _make_sai2_row('chr1', 1500, 'A', 'AGGTAA', '+', summary='0.12', overrides={
        5: '0.12', 8: '0.00', 11: '0.12', 14: '0',
    })
    res_r4_ins = md_utilities.parse_spliceai2_record(row_r4_ins, 1500, 'A', 'AGGTAA', '+', vv_tx, 'NM_000800.1')
    assert len(res_r4_ins['outcomes']) == 1
    assert '(at/within insertion; exact bp unresolved in TSV)' in res_r4_ins['outcomes'][0]['desc']
    assert '(no coupled Top-3 2D junction delta >= 0.10)' in res_r4_ins['outcomes'][0]['desc']

    # Intra-insertion JG wording says 'gain at/within inserted sequence'
    row_jg_ins = _make_sai2_row('chr1', 1500, 'A', 'AGGTAA', '+', summary='0.40', overrides={
        53: '0.40', 56: '0.0', 59: '0.40', 62: '0', 65: str(1999 - 1500),
    })
    res_jg_ins = md_utilities.parse_spliceai2_record(row_jg_ins, 1500, 'A', 'AGGTAA', '+', vv_tx, 'NM_000800.1')
    assert 'gain at/within inserted sequence' in res_jg_ins['outcomes'][0]['desc']

    # Abolished anchors reject 0.09 and accept 0.10
    row_ab_09 = _make_sai2_row('chr1', 1101, 'G', 'A', '+', summary='0.09', overrides={
        17: '0.09', 20: '0.90', 23: '0.81', 26: '0',
        68: '0.09', 71: '0.90', 74: '0.81', 77: '0', 80: str(1999 - 1101),
    })
    _, act_09, _, _, jl_09 = md_utilities._decode_spliceai2_blocks(row_ab_09, 1101)
    assert md_utilities._get_spliceai2_abolished_anchors(tx_exons, act_09, jl_09, 1101, 1101) == set()

    # (c) Option 2A: linear-usage altScale cubed with ref >= 0.30; unchanged 1.0 when ref < 0.30 or no JL
    # Measured JL ref=0.90 -> alt=0.72 => (0.72/0.90)**3 = 0.512
    row_scale_ok = _make_sai2_row('chr1', 2120, 'G', 'A', '+', summary='0.40', overrides={
        53: '0.40', 56: '0.02', 59: '0.42', 62: str(1101 - 2120), 65: str(2999 - 2120),  # Ex2 skipping
        68: '0.18', 71: '0.90', 74: '0.72', 77: '0', 80: str(2999 - 2120),               # Ex2->Ex3 JL
    })
    res_scale_ok = md_utilities.parse_spliceai2_record(row_scale_ok, 2120, 'G', 'A', '+', vv_tx, 'NM_000800.1')
    ex2_ok = [e for e in res_scale_ok['exons'] if e['num'] == 2][0]
    assert abs(ex2_ok['altScale'] - 0.512) < 1e-6

    # Measured JL ref=0.25 (< 0.30) -> altScale stays untouched (omitted / 1.0)
    row_scale_lowref = _make_sai2_row('chr1', 2120, 'G', 'A', '+', summary='0.40', overrides={
        53: '0.40', 56: '0.02', 59: '0.42', 62: str(1101 - 2120), 65: str(2999 - 2120),
        68: '0.20', 71: '0.25', 74: '0.05', 77: '0', 80: str(2999 - 2120),
    })
    res_scale_lowref = md_utilities.parse_spliceai2_record(row_scale_lowref, 2120, 'G', 'A', '+', vv_tx, 'NM_000800.1')
    ex2_lowref = [e for e in res_scale_lowref['exons'] if e['num'] == 2][0]
    assert 'altScale' not in ex2_lowref

    # No flanking JL at all -> altScale stays untouched (no fake 1 - sum(skipDeltas))
    ex2_nojl = [e for e in res_wt45_skip['exons'] if e['num'] == 2][0]
    assert 'altScale' not in ex2_nojl

    # (d) Option 3A: sign-isolated Exon skipping DL/AL binding (never bleeds onto co-located DG or unmeasured ticks)
    row_sign_iso = _make_sai2_row('chr1', 2120, 'G', 'GTT', '+', summary='0.75', overrides={
        5: '0.40', 8: '0.00', 11: '0.40', 14: '0',                                       # co-located DG at 2120
        17: '0.75', 20: '0.90', 23: '0.15', 26: '0',                                     # causal DL at Ex2 c5 (2120)
        53: '0.55', 56: '0.01', 59: '0.56', 62: str(1101 - 2120), 65: str(2999 - 2120),  # Ex2 skipping (o1)
    })
    res_sign_iso = md_utilities.parse_spliceai2_record(row_sign_iso, 2120, 'G', 'GTT', '+', vv_tx, 'NM_000800.1')
    assert res_sign_iso['outcomes'][0]['id'] == 'o1'
    assert res_sign_iso['outcomes'][0]['sDelta'] == '-0.75'
    assert res_sign_iso['outcomes'][0]['sSub'] == '(DL, 0 bp)'
    assert res_sign_iso['outcomes'][0]['sLines'] == [
        {'delta': '-0.75', 'color': '#FF0000', 'sub': '(DL, 0 bp)'},
    ]
    sites_at_2120 = [s for s in res_sign_iso['sites1D'] if s['type'] == 'don' and s['pos'] == 2120]
    assert len(sites_at_2120) == 2
    dl_site = [s for s in sites_at_2120 if s['alt'] < s['ref']][0]
    dg_site = [s for s in sites_at_2120 if s['alt'] > s['ref']][0]
    assert 'o1' in dl_site['oids']
    assert 'o1' not in dg_site['oids']
    unm_ex2_acc = [s for s in res_sign_iso['sites1D'] if s['type'] == 'acc' and s['pos'] == 1999][0]
    assert unm_ex2_acc.get('unmeasured') is True
    assert 'o1' not in unm_ex2_acc['oids']


def test_parse_spliceai2_record_rule4_uncovered_top1d():
    # 1. Exact LRBA-like minus-strand giant-intron benchmark (chr4:151014764 C>T, -, NM_001364905.1):
    # DG +0.47 (-2) + DL -0.31 (-338) with downstream canonical acceptor >32.7 kb away
    # plus unrelated Boundary-crossing junction (+0.12) upstream of transcript
    vv_lrba = {
        'tx_start': 150900000,
        'tx_end': 151015000,
        'exons': [
            {'num': 1, 'start': 151014427, 'end': 151015000},  # c5=151014426
            {'num': 2, 'start': 150950000, 'end': 150950150},  # c3=150950151 (>64 kb intron)
            {'num': 3, 'start': 150900000, 'end': 150900150},
        ]
    }
    pos_lrba = 151014764
    row_lrba = _make_sai2_row('chr4', pos_lrba, 'C', 'T', '-', summary='0.47', overrides={
        5: '0.47', 8: '0.03', 11: '0.50', 14: '-2',            # DG +0.47 at 151014762 (Ex1 5'ss, -336 bp)
        17: '0.31', 20: '0.65', 23: '0.35', 26: '-338',        # DL -0.31 at Ex1 canonical c5 (151014426)
        53: '0.12', 56: '0.01', 59: '0.13',                    # minor unrelated Boundary-crossing JG (+0.12)
        62: str(151015500 - pos_lrba), 65: str(151014900 - pos_lrba),
    })
    res_lrba = md_utilities.parse_spliceai2_record(
        row_lrba, pos_lrba, 'C', 'T', '-', vv_lrba, 'NM_001364905.1'
    )
    assert res_lrba is not None
    assert len(res_lrba['outcomes']) == 2
    assert [o['id'] for o in res_lrba['outcomes']] == ['o2', 'o1']
    assert [o['id'] for o in res_lrba['plotData']['outcomes']] == ['o2', 'o1']
    r4_lrba = res_lrba['outcomes'][0]
    assert r4_lrba['feat'] == '1D Donor gain:'
    assert r4_lrba['jDelta'] == '-'
    assert r4_lrba['jLines'] == []
    assert r4_lrba['sDelta'] == '+0.47'
    assert r4_lrba['sSub'] == '(DG, -2 bp)'
    assert r4_lrba['sLines'] == [{'delta': '+0.47', 'color': '#FF6020', 'sub': '(DG, -2 bp)'}]
    assert "(Exon 1 5'ss, -336 bp)" in r4_lrba['desc']
    assert '(partner canonical acceptor beyond +/-32.7 kb window - 2D junction not assessable)' in r4_lrba['desc']
    assert res_lrba['outcomes'][1]['feat'] == 'Boundary-crossing junction:'
    assert res_lrba['outcomes'][1]['jDelta'] == '+0.12'
    s_dg_lrba = [s for s in res_lrba['sites1D'] if s['type'] == 'don' and s['pos'] == 151014762][0]
    assert s_dg_lrba['oids'] == ['o2']
    ex_nums_lrba = [e['num'] for e in res_lrba['exons']]
    assert 1 in ex_nums_lrba and 2 in ex_nums_lrba
    assert res_lrba['plotData']['coreRegion'][0] <= 151014762 <= res_lrba['plotData']['coreRegion'][1]

    # 2. Negative tests: Rule 4 must NOT double-emit when top_1d is already covered by Rule 1, 2, 2f, or 3
    vv_std = {
        'tx_start': 1000,
        'tx_end': 5100,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},  # c5=1101
            {'num': 2, 'start': 2500, 'end': 2600},  # c3=2499, c5=2601
            {'num': 3, 'start': 5000, 'end': 5100},  # c3=4999
        ]
    }
    # Rule 1 (PE) covers DG +0.62 at j_dn['dPos']
    pos_pe = 1800
    row_cov_pe = _make_sai2_row('chr1', pos_pe, 'A', 'G', '+', summary='0.62', overrides={
        5: '0.62', 8: '0.01', 11: '0.63', 14: '0',
        53: '0.50', 56: '0.01', 59: '0.51', 62: str(1101 - pos_pe), 65: str(1700 - pos_pe),
        54: '0.58', 57: '0.01', 60: '0.59', 63: '0', 66: str(2499 - pos_pe),
    })
    res_cov_pe = md_utilities.parse_spliceai2_record(row_cov_pe, pos_pe, 'A', 'G', '+', vv_std, 'NM_000900.1')
    assert [o['feat'] for o in res_cov_pe['outcomes']] == ['Cryptic exon (Exon 1-Exon 2):']

    # Rule 2 (JG) covers AG +0.55 at cryptic 3'ss
    pos_jg = 2484
    row_cov_jg = _make_sai2_row('chr1', pos_jg, 'T', 'G', '+', summary='0.55', overrides={
        29: '0.55', 32: '0.02', 35: '0.57', 38: '0',
        53: '0.50', 56: '0.02', 59: '0.52', 62: str(1101 - pos_jg), 65: '0',
    })
    res_cov_jg = md_utilities.parse_spliceai2_record(row_cov_jg, pos_jg, 'T', 'G', '+', vv_std, 'NM_000900.1')
    assert [o['feat'] for o in res_cov_jg['outcomes']] == ["Cryptic 3'ss (Exon 2, +15 bp):"]

    # Rule 2f (Exon skipping) covers DL -0.70 on skipped Ex2 without any JL
    pos_skip = 2601
    row_cov_skip = _make_sai2_row('chr1', pos_skip, 'G', 'A', '+', summary='0.70', overrides={
        17: '0.70', 20: '0.90', 23: '0.20', 26: '0',
        53: '0.55', 56: '0.01', 59: '0.56', 62: str(1101 - pos_skip), 65: str(4999 - pos_skip),
    })
    res_cov_skip = md_utilities.parse_spliceai2_record(row_cov_skip, pos_skip, 'G', 'A', '+', vv_std, 'NM_000900.1')
    assert [o['feat'] for o in res_cov_skip['outcomes']] == ['Exon 2 skipping:']

    # Rule 3 (emitted JL) covers DL -0.65 at Ex1 c5
    pos_jl = 1101
    row_cov_jl = _make_sai2_row('chr1', pos_jl, 'G', 'A', '+', summary='0.65', overrides={
        17: '0.65', 20: '0.92', 23: '0.27', 26: '0',
        68: '0.52', 71: '0.90', 74: '0.38', 77: '0', 80: str(2499 - pos_jl),
    })
    res_cov_jl = md_utilities.parse_spliceai2_record(row_cov_jl, pos_jl, 'G', 'A', '+', vv_std, 'NM_000900.1')
    assert [o['feat'] for o in res_cov_jl['outcomes']] == ['Canonical loss (Exon 1->Exon 2):']

    # 3. Symmetric + strand giant intron acceptor (AL -0.55, unique l2 prepended over l1 -0.30)
    # and weaker uncovered AG +0.25 appended after stronger l1 -0.65
    vv_giant_p = {
        'tx_start': 1000,
        'tx_end': 62100,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},    # c5=1101
            {'num': 2, 'start': 61101, 'end': 61200},  # c3=61100 (>60 kb intron), c5=61201
            {'num': 3, 'start': 62000, 'end': 62100},  # c3=61999
        ]
    }
    pos_al = 61100
    row_al = _make_sai2_row('chr2', pos_al, 'A', 'G', '+', summary='0.55', overrides={
        41: '0.55', 44: '0.90', 47: '0.35', 50: '0',   # AL -0.55 at Ex2 c3 (Ex1 c5 >32.7 kb away)
        68: '0.30', 71: '0.85', 74: '0.55', 77: str(61201 - pos_al), 80: str(61999 - pos_al),  # Ex2->Ex3 JL (l1)
    })
    res_al = md_utilities.parse_spliceai2_record(row_al, pos_al, 'A', 'G', '+', vv_giant_p, 'NM_000901.1')
    assert [o['id'] for o in res_al['outcomes']] == ['l2', 'l1']
    assert res_al['outcomes'][0]['feat'] == '1D Acceptor loss:'
    assert "(Exon 2 canonical 3'ss)" in res_al['outcomes'][0]['desc']
    assert '(partner canonical donor beyond +/-32.7 kb window - 2D junction not assessable)' in res_al['outcomes'][0]['desc']

    row_ag_weak = _make_sai2_row('chr2', pos_al, 'A', 'G', '+', summary='0.25', overrides={
        29: '0.25', 32: '0.01', 35: '0.26', 38: '-15',  # AG +0.25 at Ex2 3'ss (+15 bp), weaker than l1 (-0.65)
        68: '0.65', 71: '0.90', 74: '0.25', 77: str(61201 - pos_al), 80: str(61999 - pos_al),
    })
    res_ag_weak = md_utilities.parse_spliceai2_record(row_ag_weak, pos_al, 'A', 'G', '+', vv_giant_p, 'NM_000901.1')
    assert [o['id'] for o in res_ag_weak['outcomes']] == ['l1', 'o1']
    assert res_ag_weak['outcomes'][1]['feat'] == '1D Acceptor gain:'
    assert "(Exon 2 3'ss, +15 bp)" in res_ag_weak['outcomes'][1]['desc']
    assert '(partner canonical donor beyond +/-32.7 kb window - 2D junction not assessable)' in res_ag_weak['outcomes'][1]['desc']

    # 4. Out-of-transcript top_1d guard (variant inside tx, top_1d outside [tx_start, tx_end] -> no fake exon)
    row_out_1d = _make_sai2_row('chr1', 1005, 'A', 'G', '+', summary='0.40', overrides={
        5: '0.40', 8: '0.01', 11: '0.41', 14: '-505',  # gPos=500 (< tx_start=1000)
    })
    res_out_1d = md_utilities.parse_spliceai2_record(row_out_1d, 1005, 'A', 'G', '+', vv_std, 'NM_000900.1')
    assert len(res_out_1d['outcomes']) == 1
    assert '(outside transcript span chr1:1000-5100)' in res_out_1d['outcomes'][0]['desc']
    assert 'Exon ' not in res_out_1d['outcomes'][0]['desc']

    # 5. Terminal exons (Exon 1 acc, last exon don -> zero IndexError/wrap-around) + deep intronic giant intron
    row_ex1_acc = _make_sai2_row('chr1', 1050, 'A', 'G', '+', summary='0.35', overrides={
        29: '0.35', 32: '0.01', 35: '0.36', 38: '0',   # AG inside Exon 1 (c3 is None)
    })
    res_ex1_acc = md_utilities.parse_spliceai2_record(row_ex1_acc, 1050, 'A', 'G', '+', vv_std, 'NM_000900.1')
    assert '(no coupled Top-3 2D junction delta >= 0.10)' in res_ex1_acc['outcomes'][0]['desc']
    assert 'Exon ' not in res_ex1_acc['outcomes'][0]['desc']

    row_last_don = _make_sai2_row('chr1', 5050, 'A', 'G', '+', summary='0.35', overrides={
        5: '0.35', 8: '0.01', 11: '0.36', 14: '0',     # DG inside last Exon 3 (c5 is None)
    })
    res_last_don = md_utilities.parse_spliceai2_record(row_last_don, 5050, 'A', 'G', '+', vv_std, 'NM_000900.1')
    assert '(no coupled Top-3 2D junction delta >= 0.10)' in res_last_don['outcomes'][0]['desc']
    assert 'Exon ' not in res_last_don['outcomes'][0]['desc']

    row_deep_giant = _make_sai2_row('chr2', 2000, 'A', 'G', '+', summary='0.45', overrides={
        5: '0.45', 8: '0.01', 11: '0.46', 14: '0',     # deep intronic DG in 60 kb Intron 1 (Ex2 c3 >32.7 kb away)
    })
    res_deep_giant = md_utilities.parse_spliceai2_record(row_deep_giant, 2000, 'A', 'G', '+', vv_giant_p, 'NM_000901.1')
    assert '(partner canonical acceptor beyond +/-32.7 kb window - 2D junction not assessable)' in res_deep_giant['outcomes'][0]['desc']

    # 6. Sign-isolated rule4_1d_bind (preserves existing site oids and never bleeds onto opposite sign)
    # plus rule4_exon_idx guarantees mapped exon appears in local_exons & coreRegion
    pos_coloc = 61201
    row_coloc = _make_sai2_row('chr2', pos_coloc, 'G', 'GTT', '+', summary='0.70', overrides={
        5: '0.40', 8: '0.05', 11: '0.45', 14: '0',     # DG +0.40 at 61201 (covered by JG o1)
        17: '0.70', 20: '0.90', 23: '0.20', 26: '0',   # DL -0.70 at 61201 (uncovered top_1d -> Rule 4 l1)
        53: '0.35', 56: '0.05', 59: '0.40', 62: '0', 65: str(61999 - pos_coloc),
    })
    res_coloc = md_utilities.parse_spliceai2_record(row_coloc, pos_coloc, 'G', 'GTT', '+', vv_giant_p, 'NM_000901.1')
    assert [o['id'] for o in res_coloc['outcomes']] == ['l1', 'o1']
    coloc_sites = [s for s in res_coloc['sites1D'] if s['type'] == 'don' and s['pos'] == 61201]
    assert len(coloc_sites) == 2
    dl_coloc = [s for s in coloc_sites if s['alt'] < s['ref']][0]
    dg_coloc = [s for s in coloc_sites if s['alt'] > s['ref']][0]
    assert set(dl_coloc['oids']) == {'l1', 'o1'}
    assert dg_coloc['oids'] == ['o1']

    vv_far_ex = {
        'tx_start': 1000,
        'tx_end': 30100,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},
            {'num': 2, 'start': 15000, 'end': 15100},
            {'num': 3, 'start': 30000, 'end': 30100},  # c3=29999
        ]
    }
    row_far_ex = _make_sai2_row('chr1', 1050, 'A', 'G', '+', summary='0.45', overrides={
        29: '0.45', 32: '0.01', 35: '0.46', 38: str(29800 - 1050),  # +199 bp ext of Ex3 c3 (200 bp before Ex3 start)
    })
    res_far_ex = md_utilities.parse_spliceai2_record(row_far_ex, 1050, 'A', 'G', '+', vv_far_ex, 'NM_000902.1')
    assert 3 in [e['num'] for e in res_far_ex['exons']]
    assert res_far_ex['plotData']['coreRegion'][1] >= 30100

    # 7. Suppressed non-canonical JL (k=1, 0.10 <= delta < 0.25) gives truthful explanation (no contradiction with full6)
    row_sup_jl = _make_sai2_row('chr1', 1101, 'G', 'A', '+', summary='0.22', overrides={
        41: '0.22', 44: '0.85', 47: '0.63', 50: str(4999 - 1101),               # AL -0.22 at Ex3 c3 (top_1d)
        68: '0.50', 71: '0.90', 74: '0.40', 77: '0', 80: str(2499 - 1101),      # JL[0] canonical Ex1->Ex2 (l1)
        69: '0.18', 72: '0.20', 75: '0.02', 78: '0', 81: str(4999 - 1101),      # JL[1] non-canon Ex1->Ex3 (<0.25)
    })
    res_sup_jl = md_utilities.parse_spliceai2_record(row_sup_jl, 1101, 'G', 'A', '+', vv_std, 'NM_000900.1')
    assert [o['id'] for o in res_sup_jl['outcomes']] == ['l1', 'l2']
    assert '(coupled 2D junction loss below primary outcome threshold - see full SpliceAI2 table)' in res_sup_jl['outcomes'][1]['desc']

    # 8. Ordering regressions: weak uncovered 1D fallback must NOT prepend ahead of stronger later 2D outcomes
    # Repro A: [o1: Boundary-crossing (+0.12), l1: Canonical loss (-0.85)] + uncovered DG +0.20 -> ['o1', 'l1', 'o2']
    row_repro_a = _make_sai2_row('chr1', 1101, 'G', 'A', '+', summary='0.20', overrides={
        5: '0.20', 8: '0.01', 11: '0.21', 14: '400',                              # uncovered DG +0.20 at 1501
        53: '0.12', 56: '0.01', 59: '0.13', 62: str(800 - 1101), 65: '50',        # Boundary-crossing (+0.12, o1)
        68: '0.85', 71: '0.92', 74: '0.07', 77: '0', 80: str(2499 - 1101),        # Canonical loss (-0.85, l1)
    })
    res_repro_a = md_utilities.parse_spliceai2_record(row_repro_a, 1101, 'G', 'A', '+', vv_std, 'NM_000900.1')
    assert [o['id'] for o in res_repro_a['outcomes']] == ['o1', 'l1', 'o2']
    assert res_repro_a['outcomes'][2]['feat'] == '1D Donor gain:'

    # Repro B: [o1: Rule 1 PE (+0.20), o2: Exon 2 skipping (+0.65)] + uncovered AG +0.30 -> ['o1', 'o2', 'o3']
    pos_repro_b = 1800
    row_repro_b = _make_sai2_row('chr1', pos_repro_b, 'A', 'G', '+', summary='0.30', overrides={
        29: '0.30', 32: '0.01', 35: '0.31', 38: str(3500 - pos_repro_b),          # uncovered AG +0.30 at 3500
        53: '0.65', 56: '0.01', 59: '0.66', 62: str(1101 - pos_repro_b), 65: str(4999 - pos_repro_b),  # Ex2 skip (o2)
        54: '0.20', 57: '0.01', 60: '0.21', 63: str(1101 - pos_repro_b), 66: str(1700 - pos_repro_b),  # PE leg1 (o1)
        55: '0.18', 58: '0.01', 61: '0.19', 64: '0', 67: str(2499 - pos_repro_b),                      # PE leg2 (o1)
    })
    res_repro_b = md_utilities.parse_spliceai2_record(row_repro_b, pos_repro_b, 'A', 'G', '+', vv_std, 'NM_000900.1')
    assert [o['id'] for o in res_repro_b['outcomes']] == ['o1', 'o2', 'o3']
    assert res_repro_b['outcomes'][0]['feat'] == 'Cryptic exon (Exon 1-Exon 2):'
    assert res_repro_b['outcomes'][1]['feat'] == 'Exon 2 skipping:'
    assert res_repro_b['outcomes'][2]['feat'] == '1D Acceptor gain:'

    # 9. Minus-strand deep intronic giant intron (DG -> Ex2 c3 >32.7 kb vs AG -> Ex1 c5 <32.7 kb)
    # and last-exon canonical AL (e_idx == exon_count - 1) with upstream partner donor >32.7 kb away
    pos_m_deep = 151013400  # ~1.0 kb downstream of Ex1 c5=151014426 (>300 bp), >63 kb from Ex2 c3=150950151
    row_m_dg = _make_sai2_row('chr4', pos_m_deep, 'C', 'T', '-', summary='0.44', overrides={
        5: '0.44', 8: '0.01', 11: '0.45', 14: '0',
    })
    res_m_dg = md_utilities.parse_spliceai2_record(row_m_dg, pos_m_deep, 'C', 'T', '-', vv_lrba, 'NM_001364905.1')
    assert '(partner canonical acceptor beyond +/-32.7 kb window - 2D junction not assessable)' in res_m_dg['outcomes'][0]['desc']
    assert 'Exon ' not in res_m_dg['outcomes'][0]['desc']

    row_m_ag = _make_sai2_row('chr4', pos_m_deep, 'C', 'T', '-', summary='0.44', overrides={
        29: '0.44', 32: '0.01', 35: '0.45', 38: '0',
    })
    res_m_ag = md_utilities.parse_spliceai2_record(row_m_ag, pos_m_deep, 'C', 'T', '-', vv_lrba, 'NM_001364905.1')
    assert '(no coupled Top-3 2D junction delta >= 0.10)' in res_m_ag['outcomes'][0]['desc']

    # Last-exon canonical AL (e_idx == exon_count - 1): Exon 3 c3=150900151, Exon 2 c5=150949999 (~50 kb away)
    pos_m_last_al = 150900151
    row_m_last_al = _make_sai2_row('chr4', pos_m_last_al, 'G', 'A', '-', summary='0.52', overrides={
        41: '0.52', 44: '0.91', 47: '0.39', 50: '0',
    })
    res_m_last_al = md_utilities.parse_spliceai2_record(
        row_m_last_al, pos_m_last_al, 'G', 'A', '-', vv_lrba, 'NM_001364905.1'
    )
    assert res_m_last_al['outcomes'][0]['feat'] == '1D Acceptor loss:'
    assert "(Exon 3 canonical 3'ss)" in res_m_last_al['outcomes'][0]['desc']
    assert '(partner canonical donor beyond +/-32.7 kb window - 2D junction not assessable)' in res_m_last_al['outcomes'][0]['desc']


def test_parse_spliceai2_record_harmonized_jlines_and_slines():
    # Helper asserting structural invariants, zero internal IDs, and zero em/en dashes in display text
    bad_dashes = (chr(8211), chr(8212))
    internal_id_re = re.compile(r'\b[ol]\d+\b')

    def check_display_hygiene(res_obj):
        assert res_obj is not None
        for out in res_obj['outcomes']:
            assert isinstance(out.get('jLines'), list)
            assert isinstance(out.get('sLines'), list)
            assert len(out['sLines']) <= 2
            texts = [out['feat'], out['jDelta'], out['jSub'], out['sDelta'], out['sSub'], out['desc']]
            for line in out['jLines'] + out['sLines']:
                assert set(line.keys()) == {'delta', 'color', 'sub'}
                texts.extend([line['delta'], line['sub']])
            for txt in texts:
                assert not internal_id_re.search(txt), 'Internal ID leaked into display text: {0}'.format(txt)
                for dash in bad_dashes:
                    assert dash not in txt, 'Disallowed dash in display text: {0}'.format(txt)

    # 0. _sai2_bp_offset formatting vs preserved _sai2_signed_int
    assert md_utilities._sai2_bp_offset(0) == '0 bp'
    assert md_utilities._sai2_bp_offset(3) == '+3 bp'
    assert md_utilities._sai2_bp_offset(-142) == '-142 bp'
    assert md_utilities._sai2_signed_int(0) == '+0'

    # 1. Rule 1 PE on + strand with arbitrary Exon 10 -> Exon 11:
    # (a) j_dn > j_up, 2 matched 1D sites (DG +3 bp, AG +120 bp) with independent colors
    vv_ex10_11 = {
        'tx_start': 10000,
        'tx_end': 15100,
        'exons': [
            {'num': 10, 'start': 10000, 'end': 10100},  # c5=10101
            {'num': 11, 'start': 15000, 'end': 15100},  # c3=14999
        ]
    }
    pos_pe_p = 12000
    # '+' strand PE: aPos=12003 (+3 bp, pe_start=12004), dPos=12120 (+120 bp, pe_end=12119, 116 bp)
    row_pe_dn_gt_up = _make_sai2_row('chrX', pos_pe_p, 'A', 'G', '+', summary='0.34', overrides={
        5: '0.34', 8: '0.05', 11: '0.39', 14: '120',                                # DG +0.34 at PE 5'ss (12120)
        29: '0.20', 32: '0.02', 35: '0.22', 38: '3',                                # AG +0.20 at PE 3'ss (12003)
        53: '0.34', 56: '0.21', 59: '0.54', 62: '120', 65: str(14999 - pos_pe_p),   # j_dn PE->Ex11 (+0.34)
        54: '0.23', 57: '0.22', 60: '0.45', 63: str(10101 - pos_pe_p), 66: '3',     # j_up Ex10->PE (+0.23)
    })
    res_dn_gt_up = md_utilities.parse_spliceai2_record(
        row_pe_dn_gt_up, pos_pe_p, 'A', 'G', '+', vv_ex10_11, 'NM_001010.1'
    )
    check_display_hygiene(res_dn_gt_up)
    o_pe1 = res_dn_gt_up['outcomes'][0]
    assert o_pe1['feat'] == 'Cryptic exon (Exon 10-Exon 11):'
    assert o_pe1['jDelta'] == '+0.34'
    assert o_pe1['jColor'] == '#FF6020'
    assert o_pe1['jLines'] == [
        {'delta': '+0.34', 'color': '#FF6020', 'sub': '(from 0.21 to 0.54, PE->Ex11)'},
        {'delta': '+0.23', 'color': '#FFA020', 'sub': '(from 0.22 to 0.45, Ex10->PE)'},
    ]
    assert o_pe1['jSub'] == '(PE->Ex11 +0.34 from 0.21 to 0.54; Ex10->PE +0.23 from 0.22 to 0.45)'
    assert o_pe1['sDelta'] == '+0.34'
    assert o_pe1['sColor'] == '#FF6020'
    assert o_pe1['sLines'] == [
        {'delta': '+0.34', 'color': '#FF6020', 'sub': '(DG, +120 bp)'},
        {'delta': '+0.20', 'color': '#FFA020', 'sub': '(AG, +3 bp)'},
    ]
    assert o_pe1['sSub'] == '(DG, +120 bp; AG +0.20, +3 bp)'

    # (b) j_up > j_dn with weak 2nd leg (0.09 <= 0.10 -> #00A020 green) and 0 matched 1D sites -> sLines == []
    row_pe_up_gt_dn = _make_sai2_row('chrX', pos_pe_p, 'A', 'G', '+', summary='0.60', overrides={
        53: '0.60', 56: '0.05', 59: '0.65', 62: str(10101 - pos_pe_p), 65: '3',     # j_up Ex10->PE (+0.60, red)
        54: '0.09', 57: '0.01', 60: '0.10', 63: '120', 66: str(14999 - pos_pe_p),   # j_dn PE->Ex11 (+0.09, green)
    })
    res_up_gt_dn = md_utilities.parse_spliceai2_record(
        row_pe_up_gt_dn, pos_pe_p, 'A', 'G', '+', vv_ex10_11, 'NM_001010.1'
    )
    check_display_hygiene(res_up_gt_dn)
    o_pe2 = res_up_gt_dn['outcomes'][0]
    assert o_pe2['jDelta'] == '+0.60'
    assert o_pe2['jColor'] == '#FF0000'
    assert o_pe2['jLines'] == [
        {'delta': '+0.60', 'color': '#FF0000', 'sub': '(from 0.05 to 0.65, Ex10->PE)'},
        {'delta': '+0.09', 'color': '#00A020', 'sub': '(from 0.01 to 0.10, PE->Ex11)'},
    ]
    assert o_pe2['sDelta'] == '-'
    assert o_pe2['sColor'] is None
    assert o_pe2['sSub'] == ''
    assert o_pe2['sLines'] == []

    # (c) Exact tie (j_up == j_dn == 0.30): deterministic sort by rank k (k=0 before k=1)
    row_pe_tie_dn0 = _make_sai2_row('chrX', pos_pe_p, 'A', 'G', '+', summary='0.30', overrides={
        53: '0.30', 56: '0.02', 59: '0.32', 62: '120', 65: str(14999 - pos_pe_p),   # k=0: PE->Ex11
        54: '0.30', 57: '0.04', 60: '0.34', 63: str(10101 - pos_pe_p), 66: '3',     # k=1: Ex10->PE
    })
    res_tie_dn0 = md_utilities.parse_spliceai2_record(
        row_pe_tie_dn0, pos_pe_p, 'A', 'G', '+', vv_ex10_11, 'NM_001010.1'
    )
    check_display_hygiene(res_tie_dn0)
    assert [line['sub'] for line in res_tie_dn0['outcomes'][0]['jLines']] == [
        '(from 0.02 to 0.32, PE->Ex11)',
        '(from 0.04 to 0.34, Ex10->PE)',
    ]

    row_pe_tie_up0 = _make_sai2_row('chrX', pos_pe_p, 'A', 'G', '+', summary='0.30', overrides={
        53: '0.30', 56: '0.04', 59: '0.34', 62: str(10101 - pos_pe_p), 65: '3',     # k=0: Ex10->PE
        54: '0.30', 57: '0.02', 60: '0.32', 63: '120', 66: str(14999 - pos_pe_p),   # k=1: PE->Ex11
    })
    res_tie_up0 = md_utilities.parse_spliceai2_record(
        row_pe_tie_up0, pos_pe_p, 'A', 'G', '+', vv_ex10_11, 'NM_001010.1'
    )
    check_display_hygiene(res_tie_up0)
    assert [line['sub'] for line in res_tie_up0['outcomes'][0]['jLines']] == [
        '(from 0.04 to 0.34, Ex10->PE)',
        '(from 0.02 to 0.32, PE->Ex11)',
    ]

    # (d) Minus-strand Rule 1 PE (Exon 7 -> Exon 8, genomic coords decrease 5'->3')
    # Exon 7 (20000..20100, c5=19999), Exon 8 (15000..15100, c3=15101)
    # Variant at 17500: PE 3'ss aPos=17620 (+120 bp), PE 5'ss dPos=17503 (+3 bp) -> pe_start=17504, pe_end=17619 (116 bp)
    vv_minus_pe = {
        'tx_start': 15000,
        'tx_end': 20100,
        'exons': [
            {'num': 7, 'start': 20000, 'end': 20100},  # c5=19999
            {'num': 8, 'start': 15000, 'end': 15100},  # c3=15101
        ]
    }
    pos_pe_m = 17500
    row_pe_minus = _make_sai2_row('chr2', pos_pe_m, 'G', 'A', '-', summary='0.41', overrides={
        5: '0.34', 8: '0.01', 11: '0.35', 14: '3',                                  # DG +0.34 at PE 5'ss (17503, +3 bp)
        29: '0.20', 32: '0.02', 35: '0.22', 38: '120',                              # AG +0.20 at PE 3'ss (17620, +120 bp)
        53: '0.41', 56: '0.10', 59: '0.51', 62: '3', 65: str(15101 - pos_pe_m),     # j_dn PE->Ex8 (+0.41)
        54: '0.24', 57: '0.03', 60: '0.27', 63: str(19999 - pos_pe_m), 66: '120',   # j_up Ex7->PE (+0.24)
    })
    res_pe_minus = md_utilities.parse_spliceai2_record(
        row_pe_minus, pos_pe_m, 'G', 'A', '-', vv_minus_pe, 'NM_002007.1'
    )
    check_display_hygiene(res_pe_minus)
    o_pe_m = res_pe_minus['outcomes'][0]
    assert o_pe_m['feat'] == 'Cryptic exon (Exon 7-Exon 8):'
    assert o_pe_m['jLines'] == [
        {'delta': '+0.41', 'color': '#FF6020', 'sub': '(from 0.10 to 0.51, PE->Ex8)'},
        {'delta': '+0.24', 'color': '#FFA020', 'sub': '(from 0.03 to 0.27, Ex7->PE)'},
    ]
    assert o_pe_m['sLines'] == [
        {'delta': '+0.34', 'color': '#FF6020', 'sub': '(DG, +3 bp)'},
        {'delta': '+0.20', 'color': '#FFA020', 'sub': '(AG, +120 bp)'},
    ]

    # (e) Rule 4 max_2d_delta ordering compatibility with Rule 1 PE outcomes
    row_pe_r4_strong = _make_sai2_row('chrX', pos_pe_p, 'A', 'G', '+', summary='0.75', overrides={
        5: '0.75', 8: '0.01', 11: '0.76', 14: '800',                                # uncovered DG +0.75 > PE max +0.34
        53: '0.34', 56: '0.21', 59: '0.54', 62: '120', 65: str(14999 - pos_pe_p),
        54: '0.23', 57: '0.22', 60: '0.45', 63: str(10101 - pos_pe_p), 66: '3',
    })
    res_pe_r4_strong = md_utilities.parse_spliceai2_record(
        row_pe_r4_strong, pos_pe_p, 'A', 'G', '+', vv_ex10_11, 'NM_001010.1'
    )
    check_display_hygiene(res_pe_r4_strong)
    assert [o['feat'] for o in res_pe_r4_strong['outcomes']] == [
        '1D Donor gain:',
        'Cryptic exon (Exon 10-Exon 11):',
    ]
    assert res_pe_r4_strong['outcomes'][0]['jLines'] == []
    assert res_pe_r4_strong['outcomes'][0]['sLines'] == [
        {'delta': '+0.75', 'color': '#FF0000', 'sub': '(DG, +800 bp)'},
    ]

    # 2. Guard 0 (oob): with top_1d + max_jxn > 0, and without top_1d / max_jxn == 0
    row_oob_full = _make_sai2_row('chrX', 9000, 'C', 'T', '+', summary='0.45', overrides={
        5: '0.45', 8: '0.01', 11: '0.46', 14: '0',
        53: '0.30', 56: '0.02', 59: '0.32', 62: '0', 65: '200',
    })
    res_oob_full = md_utilities.parse_spliceai2_record(
        row_oob_full, 9000, 'C', 'T', '+', vv_ex10_11, 'NM_001010.1'
    )
    check_display_hygiene(res_oob_full)
    o_oob1 = res_oob_full['outcomes'][0]
    assert o_oob1['jLines'] == [{'delta': '0.30', 'color': '#FF6020', 'sub': '(strand-level)'}]
    assert o_oob1['sLines'] == [{'delta': '+0.45', 'color': '#FF6020', 'sub': '(DG, 0 bp)'}]
    assert o_oob1['sSub'] == '(DG, 0 bp)'

    row_oob_empty = _make_sai2_row('chrX', 9000, 'C', 'T', '+', summary='0.15')
    res_oob_empty = md_utilities.parse_spliceai2_record(
        row_oob_empty, 9000, 'C', 'T', '+', vv_ex10_11, 'NM_001010.1'
    )
    check_display_hygiene(res_oob_empty)
    assert res_oob_empty['outcomes'][0]['jLines'] == []
    assert res_oob_empty['outcomes'][0]['sLines'] == []

    # 3. Rule 2 dual cryptic (2-site DG+AG), Rule 3 canonical loss (2-site AL+DL), and 0-site Rule 2/Rule 3
    # Exon 10 c5=10101, Exon 11 c3=14999
    pos_r2 = 10110
    row_r2_r3 = _make_sai2_row('chrX', pos_r2, 'G', 'A', '+', summary='0.52', overrides={
        5: '0.52', 8: '0.01', 11: '0.53', 14: '15',                                 # DG +0.52 at 10125 (+24 bp ext)
        29: '0.24', 32: '0.01', 35: '0.25', 38: str(14981 - pos_r2),                # AG +0.24 at 14981 (+18 bp ext)
        17: '0.35', 20: '0.90', 23: '0.55', 26: '-9',                               # DL -0.35 at Ex10 c5 (10101, -9 bp)
        41: '0.40', 44: '0.91', 47: '0.51', 50: str(14999 - pos_r2),                # AL -0.40 at Ex11 c3 (14999, +4889 bp)
        53: '0.48', 56: '0.01', 59: '0.49', 62: '15', 65: str(14981 - pos_r2),      # Dual cryptic JG
        68: '0.44', 71: '0.90', 74: '0.46', 77: '-9', 80: str(14999 - pos_r2),      # Canonical loss JL
    })
    res_r2_r3 = md_utilities.parse_spliceai2_record(
        row_r2_r3, pos_r2, 'G', 'A', '+', vv_ex10_11, 'NM_001010.1'
    )
    check_display_hygiene(res_r2_r3)
    o_dual = [o for o in res_r2_r3['outcomes'] if o['feat'].startswith('Dual cryptic')][0]
    assert o_dual['jLines'] == [{'delta': '+0.48', 'color': '#FF6020', 'sub': '(from 0.01 to 0.49)'}]
    assert o_dual['sLines'] == [
        {'delta': '+0.52', 'color': '#FF0000', 'sub': '(DG, +15 bp)'},
        {'delta': '+0.24', 'color': '#FFA020', 'sub': '(AG, +4871 bp)'},
    ]
    o_loss = [o for o in res_r2_r3['outcomes'] if o['feat'].startswith('Canonical loss')][0]
    assert o_loss['jLines'] == [{'delta': '-0.44', 'color': '#FF6020', 'sub': '(from 0.90 to 0.46)'}]
    assert o_loss['sLines'] == [
        {'delta': '-0.40', 'color': '#FF6020', 'sub': '(AL, +4889 bp)'},
        {'delta': '-0.35', 'color': '#FF6020', 'sub': '(DL, -9 bp)'},
    ]

    row_r2_r3_nosite = _make_sai2_row('chrX', pos_r2, 'G', 'A', '+', summary='0.44', overrides={
        53: '0.32', 56: '0.01', 59: '0.33', 62: '15', 65: str(14999 - pos_r2),      # Cryptic 5'ss JG without 1D site
        68: '0.44', 71: '0.90', 74: '0.46', 77: '-9', 80: str(14999 - pos_r2),      # Canonical loss JL without 1D site
    })
    res_r2_r3_nosite = md_utilities.parse_spliceai2_record(
        row_r2_r3_nosite, pos_r2, 'G', 'A', '+', vv_ex10_11, 'NM_001010.1'
    )
    check_display_hygiene(res_r2_r3_nosite)
    assert len(res_r2_r3_nosite['outcomes']) == 2
    assert all(o['sLines'] == [] and o['sDelta'] == '-' and o['sColor'] is None for o in res_r2_r3_nosite['outcomes'])

    # 4. Rule 2f multi-exon skipping (Exons 2-4 skipped -> 4 matched lost sites capped strictly to 2 strongest)
    vv_multi = {
        'tx_start': 1000,
        'tx_end': 6100,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},  # c5=1101
            {'num': 2, 'start': 2000, 'end': 2100},  # c3=1999, c5=2101
            {'num': 3, 'start': 3000, 'end': 3100},  # c3=2999, c5=3101
            {'num': 4, 'start': 4000, 'end': 4100},  # c3=3999, c5=4101
            {'num': 5, 'start': 6000, 'end': 6100},  # c3=5999
        ]
    }
    pos_mskip = 2101
    row_mskip = _make_sai2_row('chr5', pos_mskip, 'G', 'A', '+', summary='0.82', overrides={
        17: '0.82', 20: '0.92', 23: '0.10', 26: '0',                                # DL[0] -0.82 at Ex2 c5 (0 bp)
        18: '0.22', 21: '0.88', 24: '0.66', 27: str(3101 - pos_mskip),              # DL[1] -0.22 at Ex3 c5 (+1000 bp)
        41: '0.45', 44: '0.90', 47: '0.45', 50: str(1999 - pos_mskip),              # AL[0] -0.45 at Ex2 c3 (-102 bp)
        42: '0.15', 45: '0.86', 48: '0.71', 51: str(3999 - pos_mskip),              # AL[1] -0.15 at Ex4 c3 (+1898 bp)
        53: '0.61', 56: '0.01', 59: '0.62', 62: str(1101 - pos_mskip), 65: str(5999 - pos_mskip),  # Ex1->Ex5 skip
    })
    res_mskip = md_utilities.parse_spliceai2_record(
        row_mskip, pos_mskip, 'G', 'A', '+', vv_multi, 'NM_005555.1'
    )
    check_display_hygiene(res_mskip)
    o_mskip = res_mskip['outcomes'][0]
    assert o_mskip['feat'] == 'Exons 2-4 skipping:'
    assert o_mskip['sLines'] == [
        {'delta': '-0.82', 'color': '#FF0000', 'sub': '(DL, 0 bp)'},
        {'delta': '-0.45', 'color': '#FF6020', 'sub': '(AL, -102 bp)'},
    ]
    assert o_mskip['sSub'] == '(DL, 0 bp; AL -0.45, -102 bp)'


def test_spliceai2_mutyh_toe1_red_alert_cases(monkeypatch):
    # Verify MUTYH (-) / TOE1 (+) opposite-strand SpliceAI2 red-alert behavior
    rows_by_query = {
        'chr1:45340837-45340837': [
            _make_sai2_row('chr1', 45340837, 'G', 'T', '+', summary='0.83'),
            _make_sai2_row('chr1', 45340837, 'G', 'T', '-', summary='0.01'),
        ],
        'chr1:45340305-45340305': [
            _make_sai2_row('chr1', 45340305, 'G', 'A', '+', summary='0.80'),
            _make_sai2_row('chr1', 45340305, 'G', 'A', '-', summary='0.01'),
        ],
    }

    class _FakeTabix(object):
        def querys(self, query):
            return list(rows_by_query.get(query, []))

    monkeypatch.setattr(md_utilities.tabix, 'open', lambda path: _FakeTabix())

    # 1. 1-45340837-G-T viewed on TOE1 (+) (strand(+)=0.83, strand(-)=0.01 < 0.25) -> NO red alert
    var_45340837 = {'chr': '1', 'pos': 45340837, 'pos_ref': 'G', 'pos_alt': 'T'}
    vf_toe1_837 = {'strand': '+'}
    rec_toe1_837 = md_utilities.get_value_from_tabix_file(
        'SpliceAI2', '/fake/spliceai2.tsv.gz', var_45340837, vf_toe1_837
    )
    assert isinstance(rec_toe1_837, list)
    assert rec_toe1_837[4] == '+'
    assert rec_toe1_837[83] == '0.83'
    assert vf_toe1_837['_sai2_antisense'] is None

    # 2. 1-45340305-G-A viewed on MUTYH (-) (strand(-)=0.01, strand(+)=0.80 >= 0.25) -> RED ALERT linking TOE1
    var_45340305 = {'chr': '1', 'pos': 45340305, 'pos_ref': 'G', 'pos_alt': 'A'}
    vf_mutyh_305 = {'strand': '-'}
    rec_mutyh_305 = md_utilities.get_value_from_tabix_file(
        'SpliceAI2', '/fake/spliceai2.tsv.gz', var_45340305, vf_mutyh_305
    )
    assert isinstance(rec_mutyh_305, list)
    assert rec_mutyh_305[4] == '-'
    assert rec_mutyh_305[83] == '0.01'
    assert vf_mutyh_305['_sai2_antisense'] is not None
    assert vf_mutyh_305['_sai2_antisense'][4] == '+'
    assert vf_mutyh_305['_sai2_antisense'][83] == '0.80'

    other_ids_305 = [
        {
            'feature_id': 501,
            'gene_symbol': 'TOE1',
            'refseq': 'NM_025077.4',
            'c_name': '52+1G>A',
            'canonical': True,
            'strand': '+',
        }
    ]
    anti_info = md_utilities.build_spliceai2_antisense_info(
        vf_mutyh_305['_sai2_antisense'], '1-45340305-G-A', other_ids_305
    )
    assert anti_info is not None
    assert anti_info['score'] == '0.80'
    assert anti_info['strand'] == '+'
    assert anti_info['pseudoVcf'] == '1-45340305-G-A'
    assert len(anti_info['mdVariants']) == 1
    assert anti_info['mdVariants'][0]['gene_symbol'] == 'TOE1'
    assert anti_info['mdVariants'][0]['refseq'] == 'NM_025077.4'
    assert anti_info['mdVariants'][0]['c_name'] == '52+1G>A'
    assert anti_info['mdVariants'][0]['canonical'] is True
    assert anti_info['ensgGenes'] == []

    # 3. 1-45340305-G-A viewed on TOE1 (+) (strand(+)=0.80, strand(-)=0.01 < 0.25) -> NO red alert
    vf_toe1_305 = {'strand': '+'}
    rec_toe1_305 = md_utilities.get_value_from_tabix_file(
        'SpliceAI2', '/fake/spliceai2.tsv.gz', var_45340305, vf_toe1_305
    )
    assert isinstance(rec_toe1_305, list)
    assert rec_toe1_305[4] == '+'
    assert rec_toe1_305[83] == '0.80'
    assert vf_toe1_305['_sai2_antisense'] is None


def test_spliceai2_met_exon13_exon14_and_exon10_cases():
    # Verified GRCh38 MET exon geometry across RefSeq isoforms:
    # - NM_000245.4 (MANE Select): Ex10 116759391-116759490, Ex13 116771500-116771654, Ex14 116771849-116771989
    # - NM_001127500.3: Ex10 starts 54 bp earlier (116759337-116759490); Ex11-Ex15 identical GRCh38 coords
    # - NM_001324402.2: starts downstream (Ex14 of NM_000245.4 is Ex13 of 20), identical GRCh38 coords
    # - NM_001324401.3: terminates upstream at 116769909 (does not cover Ex13 or Ex14)
    met_nm_000245 = {
        'tx_start': 116672196,
        'tx_end': 116798386,
        'exons': [
            {'num': 9, 'start': 116758450, 'end': 116758620},   # c5=116758621
            {'num': 10, 'start': 116759391, 'end': 116759490},  # c3=116759390, c5=116759491
            {'num': 11, 'start': 116763050, 'end': 116763268},  # c3=116763049
            {'num': 12, 'start': 116769645, 'end': 116769791},  # c5=116769792
            {'num': 13, 'start': 116771500, 'end': 116771654},  # c3=116771499, c5=116771655
            {'num': 14, 'start': 116771849, 'end': 116771989},  # c3=116771848, c5=116771990 (141 bp)
            {'num': 15, 'start': 116774881, 'end': 116775111},  # c3=116774880
        ],
    }
    met_nm_001127500 = {
        'tx_start': 116672196,
        'tx_end': 116798386,
        'exons': [
            {'num': 9, 'start': 116758450, 'end': 116758620},
            {'num': 10, 'start': 116759337, 'end': 116759490},  # c3=116759336 (+54 bp), c5=116759491
            {'num': 11, 'start': 116763050, 'end': 116763268},
            {'num': 12, 'start': 116769645, 'end': 116769791},
            {'num': 13, 'start': 116771500, 'end': 116771654},
            {'num': 14, 'start': 116771849, 'end': 116771989},
            {'num': 15, 'start': 116774881, 'end': 116775111},
        ],
    }
    met_nm_001324402 = {
        'tx_start': 116760000,
        'tx_end': 116798386,
        'exons': [
            {'num': 11, 'start': 116769645, 'end': 116769791},
            {'num': 12, 'start': 116771500, 'end': 116771654},
            {'num': 13, 'start': 116771849, 'end': 116771989},  # c.1738G>A at 116771989
            {'num': 14, 'start': 116774881, 'end': 116775111},
        ],
    }
    met_nm_001324401 = {
        'tx_start': 116672050,
        'tx_end': 116769909,
        'exons': [
            {'num': 9, 'start': 116758450, 'end': 116758620},
            {'num': 10, 'start': 116759391, 'end': 116759490},
            {'num': 11, 'start': 116763050, 'end': 116763268},
            {'num': 12, 'start': 116769645, 'end': 116769909},  # terminal exon (c5=None), ends before Ex13/14
        ],
    }
    met_alt_map = {
        'NM_001127500.3': met_nm_001127500,
        'NM_001324402.2': met_nm_001324402,
        'NM_001324401.3': met_nm_001324401,
    }

    # 1. MET Exon 14 last nucleotide (chr7:116771989 G>A: NM_000245.4:c.3028G>A / NM_001127500.3:c.3082G>A / NM_001324402.2:c.1738G>A)
    pos_ex14_last = 116771989
    row_ex14_last = _make_sai2_row('chr7', pos_ex14_last, 'G', 'A', '+', summary='0.88', overrides={
        17: '0.88', 20: '0.90', 23: '0.02', 26: '1',                                            # DL at Ex14 c5 (116771990, +1 bp)
        41: '0.15', 44: '0.87', 47: '0.72', 50: str(116771848 - pos_ex14_last),                 # AL at Ex14 c3
        53: '0.62', 56: '0.08', 59: '0.70', 62: str(116771655 - pos_ex14_last),
        65: str(116774880 - pos_ex14_last),                                                     # JG Ex13->Ex15 skip
        68: '0.85', 71: '0.87', 74: '0.02', 77: '1', 80: str(116774880 - pos_ex14_last),        # JL Ex14->Ex15 loss
    })
    res_ex14_245 = md_utilities.parse_spliceai2_record(
        row_ex14_last, pos_ex14_last, 'G', 'A', '+', met_nm_000245, 'NM_000245.4', 'c.3028G>A'
    )
    res_ex14_500 = md_utilities.parse_spliceai2_record(
        row_ex14_last, pos_ex14_last, 'G', 'A', '+', met_nm_001127500, 'NM_001127500.3', 'c.3082G>A'
    )
    res_ex14_402 = md_utilities.parse_spliceai2_record(
        row_ex14_last, pos_ex14_last, 'G', 'A', '+', met_nm_001324402, 'NM_001324402.2', 'c.1738G>A'
    )
    assert any(o['feat'] == 'Exon 14 skipping:' for o in res_ex14_245['outcomes'])
    assert any(o['feat'] == 'Exon 14 skipping:' for o in res_ex14_500['outcomes'])
    assert any(o['feat'] == 'Exon 13 skipping:' for o in res_ex14_402['outcomes'])
    # Identical GRCh38 splice geometry across Ex13-15 -> yellow alert MUST stay silent ([])
    assert md_utilities.find_spliceai2_alt_transcripts(
        row_ex14_last, pos_ex14_last, 'G', 'A', '+', met_nm_000245, met_alt_map,
        current_transcript='NM_000245.4', gene_symbol='MET'
    ) == []

    # 2. MET Exon 13 last nucleotide (chr7:116771654 G>A): strong splicing predicted AND yellow alert silent ([])
    pos_ex13_last = 116771654
    row_ex13_last = _make_sai2_row('chr7', pos_ex13_last, 'G', 'A', '+', summary='0.76', overrides={
        17: '0.76', 20: '0.91', 23: '0.15', 26: '1',                                            # DL at Ex13 c5 (116771655, +1 bp)
        53: '0.52', 56: '0.02', 59: '0.54', 62: str(116769792 - pos_ex13_last),
        65: str(116771848 - pos_ex13_last),                                                     # JG Ex12->Ex14 skip
        68: '0.74', 71: '0.91', 74: '0.17', 77: '1', 80: str(116771848 - pos_ex13_last),        # JL Ex13->Ex14 loss
    })
    res_ex13 = md_utilities.parse_spliceai2_record(
        row_ex13_last, pos_ex13_last, 'G', 'A', '+', met_nm_000245, 'NM_000245.4', 'c.2887G>A'
    )
    assert any(o['feat'] == 'Exon 13 skipping:' for o in res_ex13['outcomes'])
    assert md_utilities.find_spliceai2_alt_transcripts(
        row_ex13_last, pos_ex13_last, 'G', 'A', '+', met_nm_000245, met_alt_map,
        current_transcript='NM_000245.4', gene_symbol='MET'
    ) == []

    # 3. MET Exon 10 yellow-alert variant 7-116759337-T-A (NM_000245.4:c.2265-54T>A -> NM_001127500.3:c.2265T>A)
    pos_ex10_337 = 116759337
    row_ex10_337 = _make_sai2_row('chr7', pos_ex10_337, 'T', 'A', '+', summary='0.57', overrides={
        29: '0.57', 32: '0.04', 35: '0.61', 38: '-1',                                           # AG +0.57 at 116759336 (Ex10 c3 on NM_001127500.3)
        53: '0.59', 56: '0.04', 59: '0.63', 62: str(116758621 - pos_ex10_337), 65: '-1',        # JG +0.59 Ex9->alt Ex10
        68: '0.35', 71: '0.90', 74: '0.54', 77: str(116758621 - pos_ex10_337),
        80: str(116759390 - pos_ex10_337),                                                      # JL -0.35 Ex9->canon Ex10
    })
    res_alt_337_new = md_utilities.find_spliceai2_alt_transcripts(
        row_ex10_337, pos_ex10_337, 'T', 'A', '+', met_nm_000245, met_alt_map,
        current_transcript='NM_000245.4', gene_symbol='MET', other_ids=[]
    )
    assert [r['refseq'] for r in res_alt_337_new] == ['NM_001127500.3']
    assert res_alt_337_new[0]['inDb'] is False
    assert res_alt_337_new[0]['maxDelta'] == '0.59'
    assert 'Exon 9->10' in res_alt_337_new[0]['summary']
    assert "Exon 10 3'ss" in res_alt_337_new[0]['summary']

    res_alt_337_db = md_utilities.find_spliceai2_alt_transcripts(
        row_ex10_337, pos_ex10_337, 'T', 'A', '+', met_nm_000245, met_alt_map,
        current_transcript='NM_000245.4', gene_symbol='MET',
        other_ids=[{
            'feature_id': 9001,
            'gene_symbol': 'MET',
            'refseq': 'NM_001127500.3',
            'c_name': '2265T>A',
            'canonical': False,
            'strand': '+',
        }]
    )
    assert [r['refseq'] for r in res_alt_337_db] == ['NM_001127500.3']
    assert res_alt_337_db[0]['inDb'] is True
    assert res_alt_337_db[0]['featureId'] == 9001
    assert res_alt_337_db[0]['cName'] == '2265T>A'

    # 4. MET Exon 10 yellow-alert variant 7-116759490-G-A (last base of Exon 10: JL -0.82 Ex10->Ex11 + JL -0.81 Ex9->alt Ex10)
    pos_ex10_490 = 116759490
    row_ex10_490 = _make_sai2_row('chr7', pos_ex10_490, 'G', 'A', '+', summary='0.85', overrides={
        17: '0.85', 20: '0.92', 23: '0.07', 26: '1',                                            # DL at Ex10 c5 (116759491)
        68: '0.82', 71: '0.90', 74: '0.08', 77: '1', 80: str(116763049 - pos_ex10_490),         # JL -0.82 Ex10->Ex11
        69: '0.81', 72: '0.84', 75: '0.03', 78: str(116758621 - pos_ex10_490),
        81: str(116759336 - pos_ex10_490),                                                      # JL -0.81 Ex9->alt Ex10
    })
    res_alt_490_new = md_utilities.find_spliceai2_alt_transcripts(
        row_ex10_490, pos_ex10_490, 'G', 'A', '+', met_nm_000245, met_alt_map,
        current_transcript='NM_000245.4', gene_symbol='MET', other_ids=[]
    )
    assert [r['refseq'] for r in res_alt_490_new] == ['NM_001127500.3']
    assert res_alt_490_new[0]['inDb'] is False
    assert res_alt_490_new[0]['maxDelta'] == '0.82'
    assert 'Exon 10->11' in res_alt_490_new[0]['summary']

    res_alt_490_db = md_utilities.find_spliceai2_alt_transcripts(
        row_ex10_490, pos_ex10_490, 'G', 'A', '+', met_nm_000245, met_alt_map,
        current_transcript='NM_000245.4', gene_symbol='MET',
        other_ids=[{
            'feature_id': 9002,
            'gene_symbol': 'MET',
            'refseq': 'NM_001127500.3',
            'c_name': '2418G>A',
            'canonical': False,
            'strand': '+',
        }]
    )
    assert [r['refseq'] for r in res_alt_490_db] == ['NM_001127500.3']
    assert res_alt_490_db[0]['inDb'] is True
    assert res_alt_490_db[0]['featureId'] == 9002
    assert res_alt_490_db[0]['cName'] == '2418G>A'


def test_spliceai2_thresholds_yaml_dynamic(monkeypatch):
    # Ensure md_resources.yaml defines all four SpliceAI2 thresholds
    assert md_utilities.predictor_thresholds['spliceai2_sub_min'] == 0.05
    assert md_utilities.predictor_thresholds['spliceai2_min'] == 0.1
    assert md_utilities.predictor_thresholds['spliceai2_mid'] == 0.25
    assert md_utilities.predictor_thresholds['spliceai2_max'] == 0.5

    vv_tx = {
        'tx_start': 1000,
        'tx_end': 5100,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},
            {'num': 2, 'start': 2000, 'end': 2100},
            {'num': 3, 'start': 5000, 'end': 5100},
        ]
    }
    pos = 1500
    # Paired PE gains (0.20 + 0.08), Ex1->Ex2 canonical loss (0.22), k=1 non-canon loss (0.26), and 1D AG (0.24)
    row = _make_sai2_row('chr7', pos, 'A', 'G', '+', summary='0.26', overrides={
        29: '0.24', 32: '0.02', 35: '0.26', 38: '-85',                                          # AG +0.24 intronic (not at PE edge)
        41: '0.22', 44: '0.90', 47: '0.68', 50: str(1999 - pos),                                # AL -0.22 at Ex2 c3
        53: '0.20', 56: '0.06', 59: '0.26', 62: str(1101 - pos), 65: str(1450 - pos),           # JG1 Ex1->PE (+0.20, ref 0.06)
        54: '0.08', 57: '0.02', 60: '0.10', 63: str(1520 - pos), 66: str(1999 - pos),           # JG2 PE->Ex2 (+0.08)
        68: '0.22', 71: '0.92', 74: '0.70', 77: str(1101 - pos), 80: str(1999 - pos),           # JL k=0 canonical Ex1->Ex2 (-0.22)
        69: '0.26', 72: '0.30', 75: '0.04', 78: str(1101 - pos), 81: str(4999 - pos),           # JL k=1 non-canon Ex1->Ex3 (-0.26)
    })

    # Baseline YAML defaults (sub_min=0.05, min=0.10, mid=0.25): Rule 1 PE, Canonical loss, Non-canonical k=1 loss, Rule 4 AG appear
    base_res = md_utilities.parse_spliceai2_record(row, pos, 'A', 'G', '+', vv_tx, 'NM_000001.1', 'c.101+400A>G')
    assert base_res is not None
    base_feats = [o['feat'] for o in base_res['outcomes']]
    assert 'Cryptic exon (Exon 1-Exon 2):' in base_feats
    assert 'Canonical loss (Exon 1->Exon 2):' in base_feats
    assert 'Non-canonical junction loss (Exon 1->Exon 3):' in base_feats
    assert any(jx.get('score') == 0.06 for jx in base_res['plotData']['refJxns'])

    # Mutate predictor_thresholds dynamically via monkeypatch -> parse_spliceai2_record & anchors react immediately
    monkeypatch.setitem(md_utilities.predictor_thresholds, 'spliceai2_min', 0.30)
    monkeypatch.setitem(md_utilities.predictor_thresholds, 'spliceai2_mid', 0.35)
    raised_res = md_utilities.parse_spliceai2_record(row, pos, 'A', 'G', '+', vv_tx, 'NM_000001.1', 'c.101+400A>G')
    assert raised_res is not None
    assert raised_res['outcomes'] == []
    assert md_utilities._get_spliceai2_abolished_anchors(
        [
            {'start': 1000, 'end': 1100, 'c5': 1101, 'c3': None},
            {'start': 2000, 'end': 2100, 'c5': 2101, 'c3': 1999},
        ],
        [{'type': 'acc', 'gPos': 1999, 'sign': -1, 'delta': 0.22}],
        [{'dPos': 1101, 'aPos': 1999, 'delta': 0.22}],
        pos,
        pos,
    ) == set()

    # Check diagnostic message dynamically formats >= 0.30 when Rule 4 fires at 0.34
    row_r4 = _make_sai2_row('chr7', pos, 'A', 'G', '+', summary='0.34', overrides={
        29: '0.34', 32: '0.02', 35: '0.36', 38: '-85',
        53: '0.20', 56: '0.02', 59: '0.22', 62: str(1101 - pos), 65: str(1450 - pos),
    })
    r4_res = md_utilities.parse_spliceai2_record(row_r4, pos, 'A', 'G', '+', vv_tx, 'NM_000001.1', 'c.101+400A>G')
    assert len(r4_res['outcomes']) == 1
    assert '>= 0.30' in r4_res['outcomes'][0]['desc']

    # Defensive fallback via .get() if spliceai2_sub_min absent, AND _SAI2_WT_ARC_MIN stays independent
    monkeypatch.delitem(md_utilities.predictor_thresholds, 'spliceai2_sub_min')
    monkeypatch.setitem(md_utilities.predictor_thresholds, 'spliceai2_min', 0.1)
    monkeypatch.setitem(md_utilities.predictor_thresholds, 'spliceai2_mid', 0.25)
    fallback_res = md_utilities.parse_spliceai2_record(row, pos, 'A', 'G', '+', vv_tx, 'NM_000001.1', 'c.101+400A>G')
    assert 'Cryptic exon (Exon 1-Exon 2):' in [o['feat'] for o in fallback_res['outcomes']]

    # Raising spliceai2_sub_min to 0.15 drops Rule 1 PE (0.08 < 0.15) while WT arc (ref=0.06 >= _SAI2_WT_ARC_MIN=0.05) stays emitted
    row_wt_arc = _make_sai2_row('chr7', pos, 'A', 'G', '+', summary='0.20', overrides={
        53: '0.20', 56: '0.06', 59: '0.26', 62: str(1101 - pos), 65: str(1999 - pos),
    })
    monkeypatch.setitem(md_utilities.predictor_thresholds, 'spliceai2_sub_min', 0.15)
    pe_suppressed = md_utilities.parse_spliceai2_record(row, pos, 'A', 'G', '+', vv_tx, 'NM_000001.1', 'c.101+400A>G')
    assert 'Cryptic exon (Exon 1-Exon 2):' not in [o['feat'] for o in pe_suppressed['outcomes']]
    wt_arc_check = md_utilities.parse_spliceai2_record(row_wt_arc, pos, 'A', 'G', '+', vv_tx, 'NM_000001.1', 'c.101+400A>G')
    assert any(jx.get('score') == 0.06 for jx in wt_arc_check['plotData']['refJxns'])


def test_spliceai2_bed_filtering_and_fallback(monkeypatch):
    class _FakeTb(object):
        def __init__(self, rows=None, err=None):
            self._rows = list(rows or [])
            self._err = err
            self.queries = []

        def querys(self, query):
            self.queries.append(query)
            if self._err is not None:
                raise self._err
            return iter(self._rows)

    var_dict = {'chr': '7', 'pos': 116759337, 'ref': 'T', 'alt': 'A'}

    # 1. BED6: matching strand returns > 0 (0.0 covered SNV), opposite strand returns 0 (unscored)
    bed6_rows = [
        ['chr7', '116759336', '116759337', 'ENSG00000105976', '0', '+'],
    ]
    monkeypatch.setattr(md_utilities.tabix, 'open', lambda path: _FakeTb(bed6_rows))
    assert md_utilities.get_value_from_tabix_file(
        'SpliceAI2Bed', '/fake/snv/spliceai2_covered.bed.gz', dict(var_dict), {'strand': '+'}
    ) == 1
    assert md_utilities.get_value_from_tabix_file(
        'SpliceAI2Bed', '/fake/snv/spliceai2_covered.bed.gz', dict(var_dict), {'strand': '-'}
    ) == 0

    # 2. BED3 backward compatibility: 3-column intervals count regardless of transcript strand
    bed3_rows = [
        ['chr7', '116759336', '116759337'],
        ['chr7', '116759330', '116759340'],
    ]
    monkeypatch.setattr(md_utilities.tabix, 'open', lambda path: _FakeTb(bed3_rows))
    assert md_utilities.get_value_from_tabix_file(
        'SpliceAI2Bed', '/fake/snv/spliceai2_covered.bed.gz', dict(var_dict), {'strand': '-'}
    ) == 2

    # 3. Empty BED query returns 0 (uncovered/intergenic)
    monkeypatch.setattr(md_utilities.tabix, 'open', lambda path: _FakeTb([]))
    assert md_utilities.get_value_from_tabix_file(
        'SpliceAI2Bed', '/fake/snv/spliceai2_covered.bed.gz', dict(var_dict), {'strand': '+'}
    ) == 0

    # 4. TabixError and unexpected exceptions return error strings cleanly instead of raising or faking >0
    monkeypatch.setattr(md_utilities.tabix, 'open', lambda path: _FakeTb(err=md_utilities.tabix.TabixError('bad index')))
    monkeypatch.setattr(md_utilities, 'send_error_email', lambda *a, **kw: None)
    monkeypatch.setattr(md_utilities, 'prepare_email_html', lambda *a, **kw: '')
    err_res = md_utilities.get_value_from_tabix_file(
        'SpliceAI2Bed', '/fake/snv/spliceai2_covered.bed.gz', dict(var_dict), {'strand': '+'}
    )
    assert isinstance(err_res, str)
    assert 'An error occured while querying SpliceAI2Bed' in err_res

    monkeypatch.setattr(md_utilities.tabix, 'open', lambda path: _FakeTb(err=RuntimeError('io fail')))
    err_res2 = md_utilities.get_value_from_tabix_file(
        'SpliceAI2Bed', '/fake/snv/spliceai2_covered.bed.gz', dict(var_dict), {'strand': '+'}
    )
    assert isinstance(err_res2, str)
    assert 'Match failed in SpliceAI2Bed' in err_res2


def test_spliceai2_outcome_additive_ui_fields():
    vv_tx = {
        'tx_start': 1000,
        'tx_end': 5100,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},
            {'num': 2, 'start': 2000, 'end': 2100},
            {'num': 3, 'start': 5000, 'end': 5100},
        ]
    }
    # 1. Guard 0 OOB
    row_oob = _make_sai2_row('chr10', 800, 'A', 'G', '+', summary='0.40', overrides={
        5: '0.40', 8: '0.0', 11: '0.40', 14: '0',
    })
    res_oob = md_utilities.parse_spliceai2_record(row_oob, 800, 'A', 'G', '+', vv_tx, 'NM_000002.1')
    assert res_oob['outcomes'][0]['coord'] == 'chr10:800'
    assert res_oob['outcomes'][0]['consequence'] == 'Variant lies outside transcribed span (chr10:1000-5100)'
    assert res_oob['outcomes'][0]['shortPhase'] == ''
    assert res_oob['outcomes'][0]['desc'] == 'Variant chr10:800 lies outside transcribed span (chr10:1000-5100)'

    # 2. Rule 1 PE (+97 bp frameshift coding vs non-coding)
    vv_pe = {
        'tx_start': 1000,
        'tx_end': 5100,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},
            {'num': 2, 'start': 5000, 'end': 5100},
        ]
    }
    pos_pe = 2597
    row_pe = _make_sai2_row('chr10', pos_pe, 'C', 'T', '+', summary='0.64', overrides={
        53: '0.58', 56: '0.01', 59: '0.59', 62: str(1101 - pos_pe), 65: str(2500 - pos_pe),
        54: '0.61', 57: '0.01', 60: '0.62', 63: '1', 66: str(4999 - pos_pe),
    })
    res_pe = md_utilities.parse_spliceai2_record(row_pe, pos_pe, 'C', 'T', '+', vv_pe, 'NM_000002.1')
    assert res_pe['outcomes'][0]['coord'] == 'chr10:2501-2597'
    assert res_pe['outcomes'][0]['consequence'] == '+97 bp intronic inclusion'
    assert res_pe['outcomes'][0]['shortPhase'] == 'frameshift'
    assert res_pe['outcomes'][0]['desc'] == 'chr10:2501-2597, +97 bp intronic inclusion'

    res_nc = md_utilities.parse_spliceai2_record(row_pe, pos_pe, 'C', 'T', '+', vv_pe, 'NR_000002.1', 'n.101C>T')
    assert res_nc['outcomes'][0]['shortPhase'] == 'non-coding'

    # 3. Rule 2 (+15 bp in-frame extension with check PTC preserved + pure intronic parenthetical split)
    row_ext = _make_sai2_row('chr7', 1101, 'G', 'A', '+', summary='0.45', overrides={
        53: '0.45', 56: '0.01', 59: '0.46', 62: '15', 65: str(4999 - 1101),
    })
    res_ext = md_utilities.parse_spliceai2_record(row_ext, 1101, 'G', 'A', '+', vv_pe, 'NM_000700.1', 'c.101+1G>A')
    r2_ext = res_ext['outcomes'][0]
    assert r2_ext['coord'] == 'chr7:1116->4999'
    assert r2_ext['consequence'] == "+15 bp exon extension at Exon 1 5'ss"
    assert r2_ext['shortPhase'] == 'in-frame'
    assert 'check PTC' in r2_ext['phase']
    assert r2_ext['desc'] == "chr7:1116->4999, +15 bp exon extension at Exon 1 5'ss"

    row_intr = _make_sai2_row('chr7', 2000, 'A', 'G', '+', summary='0.35', overrides={
        53: '0.35', 56: '0.00', 59: '0.35', 62: '-10', 65: '90',
    })
    res_intr = md_utilities.parse_spliceai2_record(row_intr, 2000, 'A', 'G', '+', vv_pe, 'NM_000700.1', 'c.101+900A>G')
    assert res_intr['outcomes'][0]['coord'] == 'chr7:1990->2090'
    assert res_intr['outcomes'][0]['consequence'] == 'intronic span 101 bp'
    assert res_intr['outcomes'][0]['shortPhase'] == ''
    assert res_intr['outcomes'][0]['desc'] == 'chr7:1990->2090 (intronic span 101 bp)'

    # 4. Rule 3 lost junction & Rule 4 1D fallback
    row_r3_r4 = _make_sai2_row('chr7', 1500, 'A', 'G', '+', summary='0.60', overrides={
        5: '0.60', 8: '0.00', 11: '0.60', 14: '0',
        68: '0.45', 71: '0.85', 74: '0.40', 77: str(1101 - 1500), 80: str(4999 - 1500),
    })
    res_r3_r4 = md_utilities.parse_spliceai2_record(row_r3_r4, 1500, 'A', 'G', '+', vv_pe, 'NM_000700.1')
    r4_out = [o for o in res_r3_r4['outcomes'] if o['id'] == 'o1'][0]
    r3_out = [o for o in res_r3_r4['outcomes'] if o['id'] == 'l1'][0]
    assert r4_out['coord'] == 'chr7:1500'
    assert r4_out['consequence'].startswith('from 0.00 to 0.60 ')
    assert r4_out['shortPhase'] == ''
    assert r4_out['desc'] == '{0}, {1}'.format(r4_out['coord'], r4_out['consequence'])
    assert r3_out['coord'] == 'chr7:1101->4999'
    assert r3_out['consequence'].startswith('from 0.85 to 0.40')
    assert r3_out['shortPhase'] == ''
    assert r3_out['desc'] == '{0}, {1}'.format(r3_out['coord'], r3_out['consequence'])


def test_spliceai2_blind_audit_backend_fixes(monkeypatch):
    # 1. Exitron + 2-bp deletion: excised indel cancels so frame matches -101 bp and SVG trunc bp == -101
    vv_exit = {
        'tx_start': 1000,
        'tx_end': 3200,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},
            {'num': 2, 'start': 2000, 'end': 2200},
            {'num': 3, 'start': 3000, 'end': 3200},
        ],
    }
    row_exit = _make_sai2_row('chr7', 2080, 'ATG', 'A', '+', summary='0.60', overrides={
        53: '0.60', 56: '0.02', 59: '0.62', 62: str(2050 - 2080), 65: str(2150 - 2080),
    })
    res_exit = md_utilities.parse_spliceai2_record(row_exit, 2080, 'ATG', 'A', '+', vv_exit, 'NM_000001.1', 'c.150_151del')
    assert res_exit['outcomes'][0]['consequence'].startswith('-101 bp intra-exonic splicing')
    assert res_exit['outcomes'][0]['shortPhase'] == 'frameshift'
    ex2_exit = [e for e in res_exit['exons'] if e['num'] == 2][0]
    assert ex2_exit['truncs'][0]['bp'] == -101

    # 2. Terminal exon exitrons (Exon 1 with c3=None and Exon 3 with c5=None)
    row_ex1_exit = _make_sai2_row('chr7', 1050, 'A', 'G', '+', summary='0.45', overrides={
        53: '0.45', 56: '0.00', 59: '0.45', 62: '-30', 65: '30',
    })
    res_ex1_exit = md_utilities.parse_spliceai2_record(row_ex1_exit, 1050, 'A', 'G', '+', vv_exit, 'NM_000001.1')
    assert res_ex1_exit['outcomes'][0]['feat'] == 'Internal exon deletion (Exon 1):'
    assert res_ex1_exit['outcomes'][0]['shortPhase'] == 'frameshift'
    assert [e for e in res_ex1_exit['exons'] if e['num'] == 1][0]['truncs'][0]['bp'] == -61

    row_ex3_exit = _make_sai2_row('chr7', 3100, 'A', 'G', '+', summary='0.45', overrides={
        53: '0.45', 56: '0.00', 59: '0.45', 62: '-30', 65: '30',
    })
    res_ex3_exit = md_utilities.parse_spliceai2_record(row_ex3_exit, 3100, 'A', 'G', '+', vv_exit, 'NM_000001.1')
    assert res_ex3_exit['outcomes'][0]['feat'] == 'Internal exon deletion (Exon 3):'
    assert [e for e in res_ex3_exit['exons'] if e['num'] == 3][0]['truncs'][0]['bp'] == -61

    # 3. Single-anchored junction with unannotated partner emits empty phase/shortPhase (partner exon size unknown)
    row_unann = _make_sai2_row('chr7', 1101, 'G', 'A', '+', summary='0.50', overrides={
        53: '0.50', 56: '0.00', 59: '0.50', 62: '12', 65: '1400',
    })
    res_unann = md_utilities.parse_spliceai2_record(row_unann, 1101, 'G', 'A', '+', vv_exit, 'NM_000001.1')
    assert res_unann['outcomes'][0]['feat'] == "Novel 3'ss from Exon 1 (+12 bp 5'ss):"
    assert res_unann['outcomes'][0]['phase'] == ''
    assert res_unann['outcomes'][0]['shortPhase'] == ''

    # 4. Monotonic YAML thresholds & missing YAML keys in get_splice_predictor_color
    monkeypatch.setitem(md_utilities.predictor_thresholds, 'spliceai2_sub_min', 0.15)
    monkeypatch.setitem(md_utilities.predictor_thresholds, 'spliceai2_min', 0.10)
    monkeypatch.setitem(md_utilities.predictor_thresholds, 'spliceai2_mid', 0.08)
    monkeypatch.setitem(md_utilities.predictor_thresholds, 'spliceai2_max', 0.06)
    sub_m, t_m, t_md, t_mx = md_utilities._get_spliceai2_thresholds()
    assert sub_m == 0.10 and t_m == 0.10 and t_md == 0.10 and t_mx == 0.10
    row_mono = _make_sai2_row('chr7', 2000, 'G', 'A', '+', summary='0.12', overrides={
        17: '0.12', 20: '0.90', 23: '0.78', 26: '201',               # DL at Exon 2 c5 (2201)
        53: '0.12', 56: '0.00', 59: '0.12', 62: '-899', 65: '999',   # Exon 2 skip (1101->2999)
    })
    monkeypatch.setitem(md_utilities.predictor_thresholds, 'spliceai2_sub_min', 0.15)
    monkeypatch.setitem(md_utilities.predictor_thresholds, 'spliceai2_min', 0.10)
    monkeypatch.setitem(md_utilities.predictor_thresholds, 'spliceai2_mid', 0.25)
    monkeypatch.setitem(md_utilities.predictor_thresholds, 'spliceai2_max', 0.50)
    res_mono = md_utilities.parse_spliceai2_record(row_mono, 2000, 'G', 'A', '+', vv_exit, 'NM_000001.1')
    assert len(res_mono['outcomes']) == 1 and res_mono['outcomes'][0]['feat'] == 'Exon 2 skipping:'
    assert res_mono['outcomes'][0]['sDelta'] == '-0.12'

    monkeypatch.delitem(md_utilities.predictor_thresholds, 'spliceai2_min')
    monkeypatch.delitem(md_utilities.predictor_thresholds, 'spliceai2_mid')
    monkeypatch.delitem(md_utilities.predictor_thresholds, 'spliceai2_max')
    assert md_utilities.get_splice_predictor_color('spliceai2', 0.10) == '#FFA020'
    assert md_utilities.get_splice_predictor_color('spliceai2', 0.25) == '#FF6020'
    assert md_utilities.get_splice_predictor_color('spliceai2', 0.50) == '#FF0000'
    monkeypatch.undo()

    # 5. Rule 1 PE checks mrna_bp >= 15 after deletion and credits flanking exon rescue height
    vv_pe_flank = {
        'tx_start': 1000,
        'tx_end': 5200,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},
            {'num': 2, 'start': 3000, 'end': 3100},
            {'num': 3, 'start': 5000, 'end': 5200},
        ],
    }
    pos_pe_del = 2000
    row_pe_shrink = _make_sai2_row('chr7', pos_pe_del, 'A' * 15, 'A', '+', summary='0.60', overrides={
        53: '0.50', 56: '0.00', 59: '0.50', 62: str(1101 - pos_pe_del), 65: str(2000 - pos_pe_del),
        54: '0.55', 57: '0.00', 60: '0.55', 63: str(2022 - pos_pe_del), 66: str(2999 - pos_pe_del),
    })
    res_pe_shrink = md_utilities.parse_spliceai2_record(row_pe_shrink, pos_pe_del, 'A' * 15, 'A', '+', vv_pe_flank, 'NM_000001.1')
    assert not any(o['feat'].startswith('Cryptic exon') for o in res_pe_shrink['outcomes'])

    row_pe_rescue = _make_sai2_row('chr7', 2000, 'A', 'G', '+', summary='0.75', overrides={
        53: '0.60', 56: '0.00', 59: '0.60', 62: str(1101 - 2000), 65: str(1900 - 2000),
        54: '0.70', 57: '0.00', 60: '0.70', 63: str(2000 - 2000), 66: str(2999 - 2000),
        68: '0.65', 71: '0.90', 74: '0.25', 77: str(1101 - 2000), 80: str(2999 - 2000),
        69: '0.65', 72: '0.90', 75: '0.25', 78: str(3101 - 2000), 81: str(4999 - 2000),
    })
    res_pe_rescue = md_utilities.parse_spliceai2_record(row_pe_rescue, 2000, 'A', 'G', '+', vv_pe_flank, 'NM_000001.1')
    ex2_rescue = [e for e in res_pe_rescue['exons'] if e['num'] == 2][0]
    assert ex2_rescue['altScale'] > 0.30
    assert ex2_rescue['lostBy'] == ['l1', 'l2']

    # 6. Skip + extension with net_bp <= 0 still retains check PTC in phase
    vv_skip_ext = {
        'tx_start': 1000,
        'tx_end': 5100,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},
            {'num': 2, 'start': 2000, 'end': 2099},  # 100 bp
            {'num': 3, 'start': 5000, 'end': 5100},
        ],
    }
    row_skip_ext = _make_sai2_row('chr7', 1101, 'G', 'A', '+', summary='0.70', overrides={
        53: '0.70', 56: '0.00', 59: '0.70', 62: '10', 65: str(4999 - 1101),  # -100 + 10 = -90 bp (in-frame + +10 ext)
    })
    res_skip_ext = md_utilities.parse_spliceai2_record(row_skip_ext, 1101, 'G', 'A', '+', vv_skip_ext, 'NM_000001.1')
    assert 'check PTC' in res_skip_ext['outcomes'][0]['phase']

    # 7. Sub-threshold canonical JL (0 < delta < sai2_min and alt < 0.02) stays in altJxns & overlapping JG+JL avoids dupes
    row_dup_sub = _make_sai2_row('chr7', 2000, 'A', 'G', '+', summary='0.20', overrides={
        53: '0.20', 56: '0.15', 59: '0.35', 62: str(1101 - 2000), 65: str(2999 - 2000),  # JG Ex1->Ex3
        68: '0.09', 71: '0.09', 74: '0.00', 77: str(1101 - 2000), 80: str(1999 - 2000),  # canon JL delta=0.09 alt=0.00
        69: '0.25', 72: '0.30', 75: '0.05', 78: str(1101 - 2000), 81: str(2999 - 2000),  # non-canon JL overlaps JG Ex1->Ex3
    })
    res_dup_sub = md_utilities.parse_spliceai2_record(row_dup_sub, 2000, 'A', 'G', '+', vv_exit, 'NM_000001.1')
    alt_pairs = [(j['d'], j['a']) for j in res_dup_sub['plotData']['altJxns'] if not j.get('unmeasured')]
    ref_pairs = [(j['d'], j['a']) for j in res_dup_sub['plotData']['refJxns'] if not j.get('unmeasured')]
    assert (1101, 1999) in alt_pairs
    assert alt_pairs.count((1101, 2999)) == 1
    assert ref_pairs.count((1101, 2999)) == 1

    # 8. SpliceAI2Bed: lazy TabixError during list(), mixed malformed row 0 + BED6, and '.' antisense strand guard
    class _LazyBoomTb(object):
        def querys(self, query):
            def _gen():
                yield ['chr7', '1', '2']
                raise md_utilities.tabix.TabixError('lazy decode err')
            return _gen()

    class _MixedBedTb(object):
        def querys(self, query):
            return iter([
                ['chr7', '10', '20'],
                ['chr7', '10', '20', 'ENSG1', '0', ' - '],
            ])

    monkeypatch.setattr(md_utilities, 'send_error_email', lambda *a, **kw: None)
    monkeypatch.setattr(md_utilities, 'prepare_email_html', lambda *a, **kw: '')
    monkeypatch.setattr(md_utilities.tabix, 'open', lambda path: _LazyBoomTb())
    lazy_res = md_utilities.get_value_from_tabix_file(
        'SpliceAI2Bed', '/fake/snv/spliceai2_covered.bed.gz', {'chr': '7', 'pos': 15, 'ref': 'A', 'alt': 'G'}, {'strand': '+'}
    )
    assert isinstance(lazy_res, str) and 'Match failed in SpliceAI2Bed' in lazy_res

    monkeypatch.setattr(md_utilities.tabix, 'open', lambda path: _MixedBedTb())
    assert md_utilities.get_value_from_tabix_file(
        'SpliceAI2Bed', '/fake/snv/spliceai2_covered.bed.gz', {'chr': '7', 'pos': 15, 'ref': 'A', 'alt': 'G'}, {'strand': '+'}
    ) == 0
    assert md_utilities.get_value_from_tabix_file(
        'SpliceAI2Bed', '/fake/snv/spliceai2_covered.bed.gz', {'chr': '7', 'pos': 15, 'ref': 'A', 'alt': 'G'}, {'strand': '-'}
    ) == 1

    class _DotStrandTb(object):
        def querys(self, query):
            return iter([['chr7', '15', 'A', 'G', '.'] + ['0'] * 78 + ['0.80']])

    monkeypatch.setattr(md_utilities.tabix, 'open', lambda path: _DotStrandTb())
    vf_dot = {'strand': '+'}
    dot_rec = md_utilities.get_value_from_tabix_file(
        'SpliceAI2', '/fake/snv/chr7.filtered.tsv.bgz', {'chr': '7', 'pos': 15, 'pos_ref': 'A', 'pos_alt': 'G', 'ref': 'A', 'alt': 'G'}, vf_dot
    )
    assert dot_rec == 'No match in SpliceAI2'
    assert vf_dot.get('_sai2_antisense') is None

    # 9. find_spliceai2_alt_transcripts skips OOB NM_alt and adjusts Trigger b2 extensions for indels
    curr_tx = {
        'tx_start': 1000,
        'tx_end': 5000,
        'exons': [
            {'num': 1, 'start': 1000, 'end': 1100},
            {'num': 2, 'start': 4000, 'end': 4200},
        ],
    }
    alt_map = {
        'NM_009999.1': {
            'tx_start': 3000,
            'tx_end': 6000,
            'exons': [
                {'num': 1, 'start': 3000, 'end': 3100},
                {'num': 2, 'start': 4000, 'end': 4200},
            ],
        },
        'NM_008888.1': {
            'tx_start': 1000,
            'tx_end': 5000,
            'exons': [
                {'num': 1, 'start': 1000, 'end': 1100},
                {'num': 2, 'start': 2000, 'end': 2100},
                {'num': 3, 'start': 4000, 'end': 4200},
            ],
        },
    }
    row_alt_indel = _make_sai2_row('chr7', 2101, 'GT', 'G', '+', summary='0.55', overrides={
        53: '0.55', 56: '0.01', 59: '0.56', 62: '16', 65: str(3999 - 2101),  # +16 bp ext - 1 bp del at 2102 = +15 bp
    })
    alt_hits = md_utilities.find_spliceai2_alt_transcripts(
        row_alt_indel, 2101, 'GT', 'G', '+', curr_tx, alt_map, current_transcript='NM_001111.1'
    )
    assert [h['refseq'] for h in alt_hits] == ['NM_008888.1']
    assert '+15 bp, in-frame' in alt_hits[0]['summary']


def test_spliceai2_consequence_severity_and_tsv_delta_exactness():
    # 1. Real MET Exon 14 c.3028+1G>A TSV row: verify exact TSV signed delta in sites1D (no alt-ref recomputation)
    #    and biological impact severity tiers across in-frame skipping, frameshift truncation, extension, and coupled JL
    vv_met = {
        'tx_start': 116672196,
        'tx_end': 116798386,
        'exons': [
            {'num': 13, 'start': 116771500, 'end': 116771654},
            {'num': 14, 'start': 116771849, 'end': 116771989},
            {'num': 15, 'start': 116774881, 'end': 116775111},
        ]
    }
    raw_met = (
        'chr7\t116771990\tG\tA\t+\t0.4\t0.25\t0.04\t0.08\t0.02\t0.01\t0.48\t0.27\t0.05\t'
        '-79\t129\t-64\t0.9\t0.02\t0.01\t0.9\t0.89\t0.88\t0.0\t0.87\t0.87\t0\t-335\t3122\t'
        '0.01\t0.01\t0.0\t0.05\t0.05\t0.01\t0.07\t0.05\t0.01\t1128\t4626\t108\t'
        '0.12\t0.02\t0.01\t0.87\t0.89\t0.87\t0.74\t0.86\t0.86\t-142\t2890\t5398\t'
        '0.56\t0.42\t0.27\t0.08\t0.07\t0.02\t0.64\t0.48\t0.28\t-335\t-79\t129\t2890\t2890\t2890\t'
        '0.87\t0.2\t0.07\t0.87\t0.87\t0.07\t0.0\t0.67\t0.0\t0\t-335\t0\t2890\t-142\t5398\t0.9'
    ).split('\t')
    res_met = md_utilities.parse_spliceai2_record(
        raw_met, 116771990, 'G', 'A', '+', vv_met, 'NM_000245.4', 'c.3028+1G>A'
    )
    by_feat = {o['feat']: o for o in res_met['outcomes']}
    assert by_feat['Exon 14 skipping:']['conseqSeverity'] == 'moderate'
    assert by_feat["Cryptic 5'ss (Exon 14, -79 bp):"]['conseqSeverity'] == 'high'
    assert by_feat["Cryptic 5'ss (Exon 14, +129 bp):"]['conseqSeverity'] == 'moderate'
    # Abolished canonical loss (0.87 -> 0.00, 0% linear retention) gets bold-black 'abolition',
    # whereas mild canonical drop (0.87 -> 0.67, 45.7% retention) stays 'neutral'
    assert by_feat['Canonical loss (Exon 14->Exon 15):']['conseqSeverity'] == 'abolition'
    assert by_feat['Canonical loss (Exon 13->Exon 14):']['conseqSeverity'] == 'neutral'
    # AL_0 has ref=0.87, alt=0.74 (0.74-0.87 = -0.13) but TSV delta_score_0=0.12 -> sites1D must carry -0.12
    al_1d = [s for s in res_met['sites1D'] if s['type'] == 'acc' and s['pos'] == 116771848][0]
    assert al_1d['delta'] == -0.12

    # 2. Uncoupled abolished canonical loss (0.87 -> 0.02): bold-black conseqMain ('abolition') + burnt-orange conseqNote ('moderate')
    row_uncoupled = _make_sai2_row('chr7', 116771990, 'G', 'A', '+', summary='0.87', overrides={
        17: '0.87', 20: '0.90', 23: '0.03', 26: '0',
        68: '0.85', 71: '0.87', 74: '0.02', 77: '0', 80: '2890',
    })
    res_unc = md_utilities.parse_spliceai2_record(
        row_uncoupled, 116771990, 'G', 'A', '+', vv_met, 'NM_000245.4'
    )
    unc_jl = res_unc['outcomes'][0]
    assert unc_jl['conseqSeverity'] == 'abolition'
    assert unc_jl['conseqNoteSeverity'] == 'moderate'
    assert unc_jl['conseqMain'] == 'from 0.87 to 0.02'
    assert 'possible intron retention or transcript loss' in unc_jl['conseqNote']

    # 2b. Uncoupled partial canonical loss (0.88 -> 0.50, 18.3% retention): moderate overall (uncoupled warning), not abolition
    row_unc_partial = _make_sai2_row('chr7', 116771990, 'G', 'A', '+', summary='0.38', overrides={
        17: '0.38', 20: '0.88', 23: '0.50', 26: '0',
        68: '0.38', 71: '0.88', 74: '0.50', 77: '0', 80: '2890',
    })
    res_unc_p = md_utilities.parse_spliceai2_record(
        row_unc_partial, 116771990, 'G', 'A', '+', vv_met, 'NM_000245.4'
    )
    assert res_unc_p['outcomes'][0]['conseqSeverity'] == 'moderate'
    assert res_unc_p['outcomes'][0]['conseqNoteSeverity'] == 'moderate'

    # 3. Pseudo-exon with intra-PE insertion: exons carries indel-adjusted bp and dominant-leg wt/alt
    vv_two = {
        'tx_start': 1000, 'tx_end': 5100,
        'exons': [{'num': 1, 'start': 1000, 'end': 1100}, {'num': 2, 'start': 5000, 'end': 5100}]
    }
    row_pe_ins = _make_sai2_row('chr10', 2520, 'A', 'ACGTG', '+', summary='0.60', overrides={
        53: '0.30', 56: '0.20', 59: '0.50', 62: str(1101 - 2520), 65: str(2500 - 2520),
        54: '0.55', 57: '0.05', 60: '0.60', 63: str(2597 - 2520), 66: str(4999 - 2520),
    })
    res_pe_ins = md_utilities.parse_spliceai2_record(
        row_pe_ins, 2520, 'A', 'ACGTG', '+', vv_two, 'NM_000002.1'
    )
    pe_out = res_pe_ins['outcomes'][0]
    assert pe_out['consequence'] == '+100 bp intronic inclusion'
    assert pe_out['conseqSeverity'] == 'high'
    pe_box = [e for e in res_pe_ins['exons'] if e.get('pseudo')][0]
    assert pe_box['bp'] == 100
    assert pe_box['wt'] == 0.05 and pe_box['alt'] == 0.60

    # 4. Canonical abolition boundary cases:
    #    - 0.85 -> 0.00 (0.00% retention) and 0.82 -> 0.07 (0.06% retention) and 0.45 -> 0.00 (0.00% retention): 'abolition'
    #    - 0.80 -> 0.66 (56.2% retention), leaky 0.98 -> 0.47 (11.0% retention), weak basal 0.25 -> 0.02, and non-canonical JL: 'neutral'
    vv_four = {
        'tx_start': 1000, 'tx_end': 9000,
        'exons': [
            {'num': 2, 'start': 1000, 'end': 1100},
            {'num': 3, 'start': 3000, 'end': 3100},
            {'num': 4, 'start': 5000, 'end': 5100},
            {'num': 5, 'start': 7000, 'end': 7100},
        ]
    }
    row_multi_jl = _make_sai2_row('chr1', 5101, 'G', 'A', '+', summary='0.85', overrides={
        # Coupled skipping Exon 3->Exon 5 (+0.73) and multi-exon skipping Exon 2->Exon 5 (+0.10)
        53: '0.73', 56: '0.03', 59: '0.77', 62: str(3101 - 5101), 65: str(6999 - 5101),
        54: '0.10', 57: '0.00', 60: '0.10', 63: str(1101 - 5101), 66: str(6999 - 5101),
        # JL_0: Exon 4->Exon 5 (5101 -> 6999): 0.85 -> 0.00 (-0.85) -> abolition
        68: '0.85', 71: '0.85', 74: '0.00', 77: '0', 80: str(6999 - 5101),
        # JL_1: Exon 3->Exon 4 (3101 -> 4999): 0.82 -> 0.07 (-0.75) -> abolition
        69: '0.75', 72: '0.82', 75: '0.07', 78: str(3101 - 5101), 81: str(4999 - 5101),
        # JL_2: Exon 2->Exon 3 (1101 -> 2999): 0.80 -> 0.66 (-0.14) -> neutral
        70: '0.14', 73: '0.80', 76: '0.66', 79: str(1101 - 5101), 82: str(2999 - 5101),
    })
    res_mjl = md_utilities.parse_spliceai2_record(
        row_multi_jl, 5101, 'G', 'A', '+', vv_four, 'NM_000003.1'
    )
    mjl_by_feat = {o['feat']: o for o in res_mjl['outcomes']}
    assert mjl_by_feat['Canonical loss (Exon 4->Exon 5):']['conseqSeverity'] == 'abolition'
    assert mjl_by_feat['Canonical loss (Exon 3->Exon 4):']['conseqSeverity'] == 'abolition'
    assert mjl_by_feat['Canonical loss (Exon 2->Exon 3):']['conseqSeverity'] == 'neutral'

    # Leaky high-WT drop (0.98 -> 0.47, delta=0.51, ~11% retention), regulated wipeout (0.45 -> 0.00), and non-canonical JL (0.40 -> 0.00)
    row_edge_jl = _make_sai2_row('chr1', 5101, 'G', 'A', '+', summary='0.51', overrides={
        53: '0.50', 56: '0.02', 59: '0.52', 62: str(1101 - 5101), 65: str(6999 - 5101),
        # JL_0: Exon 4->Exon 5 leaky 0.98 -> 0.47 (-0.51) -> neutral
        68: '0.51', 71: '0.98', 74: '0.47', 77: '0', 80: str(6999 - 5101),
        # JL_1: Exon 3->Exon 4 regulated wipeout 0.45 -> 0.00 (-0.45) -> abolition
        69: '0.45', 72: '0.45', 75: '0.00', 78: str(3101 - 5101), 81: str(4999 - 5101),
        # JL_2: Non-canonical Exon 2->Exon 4 (1101 -> 4999) 0.40 -> 0.00 (-0.40) -> neutral
        70: '0.40', 73: '0.40', 76: '0.00', 79: str(1101 - 5101), 82: str(4999 - 5101),
    })
    res_ejl = md_utilities.parse_spliceai2_record(
        row_edge_jl, 5101, 'G', 'A', '+', vv_four, 'NM_000003.1'
    )
    ejl_by_feat = {o['feat']: o for o in res_ejl['outcomes']}
    assert ejl_by_feat['Canonical loss (Exon 4->Exon 5):']['conseqSeverity'] == 'neutral'
    assert ejl_by_feat['Canonical loss (Exon 3->Exon 4):']['conseqSeverity'] == 'abolition'
    assert ejl_by_feat['Non-canonical junction loss (Exon 2->Exon 4):']['conseqSeverity'] == 'neutral'

    # 5. Rule 4 1D canonical boundary abolition vs Rule 4 out-of-bounds
    vv_long_intron = {
        'tx_start': 1000, 'tx_end': 60100,
        'exons': [{'num': 1, 'start': 1000, 'end': 1100}, {'num': 2, 'start': 60000, 'end': 60100}]
    }
    row_r4_abol = _make_sai2_row('chr1', 1101, 'G', 'A', '+', summary='0.88', overrides={
        17: '0.88', 20: '0.90', 23: '0.02', 26: '0',
    })
    res_r4_abol = md_utilities.parse_spliceai2_record(
        row_r4_abol, 1101, 'G', 'A', '+', vv_long_intron, 'NM_000004.1'
    )
    r4_abol = res_r4_abol['outcomes'][0]
    assert r4_abol['feat'] == '1D Donor loss:'
    assert r4_abol['conseqSeverity'] == 'abolition'
    assert r4_abol['conseqNoteSeverity'] == 'moderate'
    assert r4_abol['conseqMain'] == "from 0.90 to 0.02 (Exon 1 canonical 5'ss)"

    row_r4_oob = _make_sai2_row('chr1', 1050, 'G', 'A', '+', summary='0.60', overrides={
        17: '0.60', 20: '0.80', 23: '0.20', 26: '-200',
    })
    res_r4_oob = md_utilities.parse_spliceai2_record(
        row_r4_oob, 1050, 'G', 'A', '+', vv_long_intron, 'NM_000004.1'
    )
    r4_oob = res_r4_oob['outcomes'][0]
    assert r4_oob['conseqSeverity'] == 'neutral'
    assert r4_oob['conseqNoteSeverity'] == 'neutral'


## Deprecated - function managed by missense_visual API, not used in MobiDetails anymore

# @pytest.mark.parametrize(('file', 'chrom', 'start', 'end', 'gene_symbol', 'refseq', 'var_pos', 'searched_score', 'searched_field'), (
#     (md_utilities.local_files['ms_visual_gnomad']['abs_path'], 'X', 33211285, 33211287, 'DMD', 'NM_004006.3',  33211286, 15.670000076293945, 'cadd_v1.7'),
#     (md_utilities.local_files['ms_visual_gnomad']['abs_path'], 'X', 33211285, 33211287, 'DMD', 'NM_004006.3',  33211286, 'nan', 'bayesdel'),
#     (md_utilities.local_files['ms_visual_clinvar']['abs_path'], 'X', 33211255, 33211587, 'DMD', 'NM_004006.3',  33211312, 19.25, 'cadd_v1.7'),
#     (md_utilities.local_files['ms_visual_clinvar']['abs_path'], 'X', 33211255, 33211587, 'DMD', 'NM_004006.3',  33211312, 'Pathogenic', 'CLNSIG'),
# ))
# def test_ms_vis_parse_gene_variant_record(file, chrom, start, end, gene_symbol, refseq, var_pos, searched_score, searched_field):
#     test_variants = md_utilities.ms_vis_parse_gene_variant_record(file, chrom, start, end, gene_symbol, refseq)
#     for test_variant in test_variants:
#         if 'pos' in test_variant and \
#                 test_variant['pos'] == var_pos:
#             print(test_variant)
#             assert str(searched_score) == str(test_variant[searched_field])


#
# @pytest.mark.parametrize(('caller', 'param', 'value'), (
#     ('cli', 'variant_g_hgvs', 'NC_000001.11:g.40817273T>G'),
#     ('cli', 'variant_hgvs', 'NM_005422.2:c.5040G>T'),
#     ('browser', 'caller', 'browser'),
# ))
# def test_get_post_param(app, caller, param, value):
#     assert md_utilities.get_post_param(caller, param) == value
# scoreswt = ['GGTGGTCTCCAGCCTTTTACAGG\t-8.62', 'GTGGTCTCCAGCCTTTTACAGGT\t-15.00', 'TGGTCTCCAGCCTTTTACAGGTA\t5.22', 'GGTCTCCAGCCTTTTACAGGTAA\t-10.77', 'GTCTCCAGCCTTTTACAGGTAAT\t-26.67', 'TCTCCAGCCTTTTACAGGTAATG\t-27.62', 'CTCCAGCCTTTTACAGGTAATGT\t-11.72', 'TCCAGCCTTTTACAGGTAATGTG\t-11.21', 'CCAGCCTTTTACAGGTAATGTGG\t-15.62', 'CAGCCTTTTACAGGTAATGTGGA\t-22.41', 'AGCCTTTTACAGGTAATGTGGAG\t-25.73', 'GCCTTTTACAGGTAATGTGGAGG\t-12.15', 'CCTTTTACAGGTAATGTGGAGGT\t-27.04', 'CTTTTACAGGTAATGTGGAGGTC\t-10.80', 'TTTTACAGGTAATGTGGAGGTCC\t-13.64', 'TTTACAGGTAATGTGGAGGTCCT\t-24.18', 'TTACAGGTAATGTGGAGGTCCTC\t-35.55', 'TACAGGTAATGTGGAGGTCCTCT\t-23.70', 'ACAGGTAATGTGGAGGTCCTCTA\t-22.70', 'CAGGTAATGTGGAGGTCCTCTAA\t-25.09', 'AGGTAATGTGGAGGTCCTCTAAA\t-23.02', 'GGTAATGTGGAGGTCCTCTAAAT\t-20.93', 'GTAATGTGGAGGTCCTCTAAATT\t-10.23', '']
# scoresmt = ['GGTGGTCTCCAGCCTTTTACAGA\t-8.20', 'GTGGTCTCCAGCCTTTTACAGAT\t-14.75', 'TGGTCTCCAGCCTTTTACAGATA\t4.51', 'GGTCTCCAGCCTTTTACAGATAA\t-19.52', 'GTCTCCAGCCTTTTACAGATAAT\t-18.71', 'TCTCCAGCCTTTTACAGATAATG\t-19.24', 'CTCCAGCCTTTTACAGATAATGT\t-11.20', 'TCCAGCCTTTTACAGATAATGTG\t-11.13', 'CCAGCCTTTTACAGATAATGTGG\t-15.36', 'CAGCCTTTTACAGATAATGTGGA\t-21.98', 'AGCCTTTTACAGATAATGTGGAG\t-25.75', 'GCCTTTTACAGATAATGTGGAGG\t-11.23', 'CCTTTTACAGATAATGTGGAGGT\t-26.14', 'CTTTTACAGATAATGTGGAGGTC\t-10.16', 'TTTTACAGATAATGTGGAGGTCC\t-12.89', 'TTTACAGATAATGTGGAGGTCCT\t-25.08', 'TTACAGATAATGTGGAGGTCCTC\t-35.69', 'TACAGATAATGTGGAGGTCCTCT\t-23.45', 'ACAGATAATGTGGAGGTCCTCTA\t-22.62', 'CAGATAATGTGGAGGTCCTCTAA\t-24.86', 'AGATAATGTGGAGGTCCTCTAAA\t-22.87', 'GATAATGTGGAGGTCCTCTAAAT\t-19.36', 'ATAATGTGGAGGTCCTCTAAATT\t-9.76', '']
#
# result = {2: ['TGGTCTCCAGCCTTTTACAGGTA', '5.22', 'TGGTCTCCAGCCTTTTACAGATA', '4.51', -15.74]}
#
# @pytest.mark.parametrize(('cutoff', 'threshold', 'scoreswt', 'scoresmt', 'result'), (
#     (0.15, 3, scoreswt, scoresmt, result)
# ))
# def test_select_mes_scores(cutoff, threshold, scoreswt, scoresmt, result):
#     signif_scores3 = md_utilities.select_mes_scores(scoreswt, scoresmt, cutoff, threshold)
#     assert signifscore3 == result
