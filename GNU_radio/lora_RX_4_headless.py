#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#
# SPDX-License-Identifier: GPL-3.0
#
# GNU Radio Python Flow Graph
# Title: Lora Rx 4 Headless
# Author: Tapparel Joachim@EPFL,TCL
# GNU Radio version: 3.10.11.0

from gnuradio import analog
from gnuradio import blocks
from gnuradio import filter
from gnuradio.filter import firdes
from gnuradio import gr
from gnuradio.fft import window
import sys
import signal
from argparse import ArgumentParser
from gnuradio.eng_arg import eng_float, intx
from gnuradio import eng_notation
from gnuradio import network
from gnuradio import uhd
import time
from gnuradio import zeromq
import datetime
import gnuradio.lora_sdr as lora_sdr
import numpy as np
import threading




class lora_RX_4_headless(gr.top_block):

    def __init__(self):
        gr.top_block.__init__(self, "Lora Rx 4 Headless", catch_exceptions=True)
        self.flowgraph_started = threading.Event()

        ##################################################
        # Variables
        ##################################################
        self.soft_decoding = soft_decoding = True
        self.sf = sf = 7
        self.samp_rate = samp_rate = 625000
        self.pay_len = pay_len = 11
        self.impl_head = impl_head = False
        self.has_crc = has_crc = True
        self.filename = filename = "PGS_IQ_{}.txt".format(datetime.datetime.utcnow().strftime("%Y%m%d_%H%M%S"))
        self.cr = cr = 1
        self.center_freq = center_freq = 437.2e6
        self.bw = bw = 125000

        ##################################################
        # Blocks
        ##################################################

        self.zeromq_pub_sink_0 = zeromq.pub_sink(gr.sizeof_gr_complex, 1, 'tcp://0.0.0.0:12000', 100, False, (-1), '', True, True)
        self.uhd_usrp_source_0 = uhd.usrp_source(
            ",".join(("serial=3278E48", '')),
            uhd.stream_args(
                cpu_format="fc32",
                args='',
                channels=list(range(0,1)),
            ),
        )
        self.uhd_usrp_source_0.set_samp_rate(samp_rate)
        # No synchronization enforced.

        self.uhd_usrp_source_0.set_center_freq(center_freq, 0)
        self.uhd_usrp_source_0.set_antenna('TX/RX', 0)
        self.uhd_usrp_source_0.set_gain(100, 0)
        self.uhd_usrp_source_0.set_min_output_buffer((int(np.ceil(samp_rate/bw*(2**sf+2)))))
        self.network_tcp_sink_0_0_0_1_0_0_0_0_0 = network.tcp_sink(gr.sizeof_float, 1, '127.0.0.1', 11700,2)
        self.network_tcp_sink_0_0_0_1_0_0_0_0 = network.tcp_sink(gr.sizeof_float, 1, '127.0.0.1', 11701,2)
        self.network_tcp_sink_0_0_0_1_0_0_0 = network.tcp_sink(gr.sizeof_float, 1, '127.0.0.1', 11702,2)
        self.network_tcp_sink_0_0_0_1_0_0 = network.tcp_sink(gr.sizeof_float, 1, '127.0.0.1', 11703,2)
        self.network_tcp_sink_0_0_0_1_0 = network.tcp_sink(gr.sizeof_float, 1, '127.0.0.1', 11704,2)
        self.network_tcp_sink_0_0_0_1 = network.tcp_sink(gr.sizeof_char, 1, '127.0.0.1', 11604,2)
        self.network_tcp_sink_0_0_0_0 = network.tcp_sink(gr.sizeof_char, 1, '127.0.0.1', 11603,2)
        self.network_tcp_sink_0_0_0 = network.tcp_sink(gr.sizeof_char, 1, '127.0.0.1', 11601,2)
        self.network_tcp_sink_0_0 = network.tcp_sink(gr.sizeof_char, 1, '127.0.0.1', 11600,2)
        self.network_tcp_sink_0 = network.tcp_sink(gr.sizeof_char, 1, '127.0.0.1', 11602,2)
        self.low_pass_filter_0_0_1_0 = filter.fir_filter_ccf(
            1,
            firdes.low_pass(
                1,
                samp_rate,
                62500,
                1000,
                window.WIN_HAMMING,
                6.76))
        self.low_pass_filter_0_0_1 = filter.fir_filter_ccf(
            1,
            firdes.low_pass(
                1,
                samp_rate,
                62500,
                1000,
                window.WIN_HAMMING,
                6.76))
        self.low_pass_filter_0_0_0 = filter.fir_filter_ccf(
            1,
            firdes.low_pass(
                1,
                samp_rate,
                62500,
                1000,
                window.WIN_HAMMING,
                6.76))
        self.low_pass_filter_0_0 = filter.fir_filter_ccf(
            1,
            firdes.low_pass(
                1,
                samp_rate,
                62500,
                1000,
                window.WIN_HAMMING,
                6.76))
        self.low_pass_filter_0 = filter.fir_filter_ccf(
            1,
            firdes.low_pass(
                1,
                samp_rate,
                62500,
                1000,
                window.WIN_HAMMING,
                6.76))
        self.lora_sdr_header_decoder_0_1_0_0 = lora_sdr.header_decoder(impl_head, cr, pay_len, has_crc, False, True)
        self.lora_sdr_header_decoder_0_1_0 = lora_sdr.header_decoder(impl_head, cr, pay_len, has_crc, False, True)
        self.lora_sdr_header_decoder_0_1 = lora_sdr.header_decoder(impl_head, cr, pay_len, has_crc, False, True)
        self.lora_sdr_header_decoder_0_0 = lora_sdr.header_decoder(impl_head, cr, pay_len, has_crc, False, True)
        self.lora_sdr_header_decoder_0 = lora_sdr.header_decoder(impl_head, cr, pay_len, has_crc, False, True)
        self.lora_sdr_hamming_dec_0_1_0_0 = lora_sdr.hamming_dec(soft_decoding)
        self.lora_sdr_hamming_dec_0_1_0 = lora_sdr.hamming_dec(soft_decoding)
        self.lora_sdr_hamming_dec_0_1 = lora_sdr.hamming_dec(soft_decoding)
        self.lora_sdr_hamming_dec_0_0 = lora_sdr.hamming_dec(soft_decoding)
        self.lora_sdr_hamming_dec_0 = lora_sdr.hamming_dec(soft_decoding)
        self.lora_sdr_gray_mapping_0_1_0_0 = lora_sdr.gray_mapping( soft_decoding)
        self.lora_sdr_gray_mapping_0_1_0 = lora_sdr.gray_mapping( soft_decoding)
        self.lora_sdr_gray_mapping_0_1 = lora_sdr.gray_mapping( soft_decoding)
        self.lora_sdr_gray_mapping_0_0 = lora_sdr.gray_mapping( soft_decoding)
        self.lora_sdr_gray_mapping_0 = lora_sdr.gray_mapping( soft_decoding)
        self.lora_sdr_frame_sync_0_1_0_0 = lora_sdr.frame_sync(int(437.450e6), bw, sf, impl_head, [18], (int(samp_rate/bw)),8)
        self.lora_sdr_frame_sync_0_1_0 = lora_sdr.frame_sync(int(437.325e6), bw, sf, impl_head, [18], (int(samp_rate/bw)),8)
        self.lora_sdr_frame_sync_0_1 = lora_sdr.frame_sync(int(437.075e6), bw, sf, impl_head, [18], (int(samp_rate/bw)),8)
        self.lora_sdr_frame_sync_0_0 = lora_sdr.frame_sync(int(436.950e6), bw, sf, impl_head, [18], (int(samp_rate/bw)),8)
        self.lora_sdr_frame_sync_0 = lora_sdr.frame_sync(int(center_freq), bw, sf, impl_head, [18], (int(samp_rate/bw)),8)
        self.lora_sdr_fft_demod_0_1_0_0 = lora_sdr.fft_demod( soft_decoding, True)
        self.lora_sdr_fft_demod_0_1_0 = lora_sdr.fft_demod( soft_decoding, True)
        self.lora_sdr_fft_demod_0_1 = lora_sdr.fft_demod( soft_decoding, True)
        self.lora_sdr_fft_demod_0_0 = lora_sdr.fft_demod( soft_decoding, True)
        self.lora_sdr_fft_demod_0 = lora_sdr.fft_demod( soft_decoding, True)
        self.lora_sdr_dewhitening_0_1_0_0 = lora_sdr.dewhitening()
        self.lora_sdr_dewhitening_0_1_0 = lora_sdr.dewhitening()
        self.lora_sdr_dewhitening_0_1 = lora_sdr.dewhitening()
        self.lora_sdr_dewhitening_0_0 = lora_sdr.dewhitening()
        self.lora_sdr_dewhitening_0 = lora_sdr.dewhitening()
        self.lora_sdr_deinterleaver_0_1_0_0 = lora_sdr.deinterleaver( soft_decoding)
        self.lora_sdr_deinterleaver_0_1_0 = lora_sdr.deinterleaver( soft_decoding)
        self.lora_sdr_deinterleaver_0_1 = lora_sdr.deinterleaver( soft_decoding)
        self.lora_sdr_deinterleaver_0_0 = lora_sdr.deinterleaver( soft_decoding)
        self.lora_sdr_deinterleaver_0 = lora_sdr.deinterleaver( soft_decoding)
        self.lora_sdr_crc_verif_0_1_0_0 = lora_sdr.crc_verif( 2, False)
        self.lora_sdr_crc_verif_0_1_0 = lora_sdr.crc_verif( 2, False)
        self.lora_sdr_crc_verif_0_1 = lora_sdr.crc_verif( 2, False)
        self.lora_sdr_crc_verif_0_0 = lora_sdr.crc_verif( 2, False)
        self.lora_sdr_crc_verif_0 = lora_sdr.crc_verif( 2, False)
        self.blocks_multiply_xx_0_0_0_0 = blocks.multiply_vcc(1)
        self.blocks_multiply_xx_0_0_0 = blocks.multiply_vcc(1)
        self.blocks_multiply_xx_0_0 = blocks.multiply_vcc(1)
        self.blocks_multiply_xx_0 = blocks.multiply_vcc(1)
        self.blocks_file_sink_0 = blocks.file_sink(gr.sizeof_gr_complex*1, filename, True)
        self.blocks_file_sink_0.set_unbuffered(True)
        self.analog_sig_source_x_0_1_0 = analog.sig_source_c(samp_rate, analog.GR_COS_WAVE, (-250000), 1, 0, 0)
        self.analog_sig_source_x_0_1 = analog.sig_source_c(samp_rate, analog.GR_COS_WAVE, (-125000), 1, 0, 0)
        self.analog_sig_source_x_0_0 = analog.sig_source_c(samp_rate, analog.GR_COS_WAVE, 250000, 1, 0, 0)
        self.analog_sig_source_x_0 = analog.sig_source_c(samp_rate, analog.GR_COS_WAVE, 125000, 1, 0, 0)


        ##################################################
        # Connections
        ##################################################
        self.msg_connect((self.lora_sdr_header_decoder_0, 'frame_info'), (self.lora_sdr_frame_sync_0, 'frame_info'))
        self.msg_connect((self.lora_sdr_header_decoder_0_0, 'frame_info'), (self.lora_sdr_frame_sync_0_0, 'frame_info'))
        self.msg_connect((self.lora_sdr_header_decoder_0_1, 'frame_info'), (self.lora_sdr_frame_sync_0_1, 'frame_info'))
        self.msg_connect((self.lora_sdr_header_decoder_0_1_0, 'frame_info'), (self.lora_sdr_frame_sync_0_1_0, 'frame_info'))
        self.msg_connect((self.lora_sdr_header_decoder_0_1_0_0, 'frame_info'), (self.lora_sdr_frame_sync_0_1_0_0, 'frame_info'))
        self.connect((self.analog_sig_source_x_0, 0), (self.blocks_multiply_xx_0_0, 1))
        self.connect((self.analog_sig_source_x_0_0, 0), (self.blocks_multiply_xx_0, 1))
        self.connect((self.analog_sig_source_x_0_1, 0), (self.blocks_multiply_xx_0_0_0, 1))
        self.connect((self.analog_sig_source_x_0_1_0, 0), (self.blocks_multiply_xx_0_0_0_0, 1))
        self.connect((self.blocks_multiply_xx_0, 0), (self.low_pass_filter_0, 0))
        self.connect((self.blocks_multiply_xx_0_0, 0), (self.low_pass_filter_0_0, 0))
        self.connect((self.blocks_multiply_xx_0_0_0, 0), (self.low_pass_filter_0_0_1, 0))
        self.connect((self.blocks_multiply_xx_0_0_0_0, 0), (self.low_pass_filter_0_0_1_0, 0))
        self.connect((self.lora_sdr_crc_verif_0, 0), (self.network_tcp_sink_0, 0))
        self.connect((self.lora_sdr_crc_verif_0_0, 0), (self.network_tcp_sink_0_0, 0))
        self.connect((self.lora_sdr_crc_verif_0_1, 0), (self.network_tcp_sink_0_0_0, 0))
        self.connect((self.lora_sdr_crc_verif_0_1_0, 0), (self.network_tcp_sink_0_0_0_0, 0))
        self.connect((self.lora_sdr_crc_verif_0_1_0_0, 0), (self.network_tcp_sink_0_0_0_1, 0))
        self.connect((self.lora_sdr_deinterleaver_0, 0), (self.lora_sdr_hamming_dec_0, 0))
        self.connect((self.lora_sdr_deinterleaver_0_0, 0), (self.lora_sdr_hamming_dec_0_0, 0))
        self.connect((self.lora_sdr_deinterleaver_0_1, 0), (self.lora_sdr_hamming_dec_0_1, 0))
        self.connect((self.lora_sdr_deinterleaver_0_1_0, 0), (self.lora_sdr_hamming_dec_0_1_0, 0))
        self.connect((self.lora_sdr_deinterleaver_0_1_0_0, 0), (self.lora_sdr_hamming_dec_0_1_0_0, 0))
        self.connect((self.lora_sdr_dewhitening_0, 0), (self.lora_sdr_crc_verif_0, 0))
        self.connect((self.lora_sdr_dewhitening_0_0, 0), (self.lora_sdr_crc_verif_0_0, 0))
        self.connect((self.lora_sdr_dewhitening_0_1, 0), (self.lora_sdr_crc_verif_0_1, 0))
        self.connect((self.lora_sdr_dewhitening_0_1_0, 0), (self.lora_sdr_crc_verif_0_1_0, 0))
        self.connect((self.lora_sdr_dewhitening_0_1_0_0, 0), (self.lora_sdr_crc_verif_0_1_0_0, 0))
        self.connect((self.lora_sdr_fft_demod_0, 0), (self.lora_sdr_gray_mapping_0, 0))
        self.connect((self.lora_sdr_fft_demod_0_0, 0), (self.lora_sdr_gray_mapping_0_0, 0))
        self.connect((self.lora_sdr_fft_demod_0_1, 0), (self.lora_sdr_gray_mapping_0_1, 0))
        self.connect((self.lora_sdr_fft_demod_0_1_0, 0), (self.lora_sdr_gray_mapping_0_1_0, 0))
        self.connect((self.lora_sdr_fft_demod_0_1_0_0, 0), (self.lora_sdr_gray_mapping_0_1_0_0, 0))
        self.connect((self.lora_sdr_frame_sync_0, 0), (self.lora_sdr_fft_demod_0, 0))
        self.connect((self.lora_sdr_frame_sync_0, 1), (self.network_tcp_sink_0_0_0_1_0_0_0, 0))
        self.connect((self.lora_sdr_frame_sync_0_0, 0), (self.lora_sdr_fft_demod_0_0, 0))
        self.connect((self.lora_sdr_frame_sync_0_0, 1), (self.network_tcp_sink_0_0_0_1_0_0_0_0_0, 0))
        self.connect((self.lora_sdr_frame_sync_0_1, 0), (self.lora_sdr_fft_demod_0_1, 0))
        self.connect((self.lora_sdr_frame_sync_0_1, 1), (self.network_tcp_sink_0_0_0_1_0_0_0_0, 0))
        self.connect((self.lora_sdr_frame_sync_0_1_0, 0), (self.lora_sdr_fft_demod_0_1_0, 0))
        self.connect((self.lora_sdr_frame_sync_0_1_0, 1), (self.network_tcp_sink_0_0_0_1_0_0, 0))
        self.connect((self.lora_sdr_frame_sync_0_1_0_0, 0), (self.lora_sdr_fft_demod_0_1_0_0, 0))
        self.connect((self.lora_sdr_frame_sync_0_1_0_0, 1), (self.network_tcp_sink_0_0_0_1_0, 0))
        self.connect((self.lora_sdr_gray_mapping_0, 0), (self.lora_sdr_deinterleaver_0, 0))
        self.connect((self.lora_sdr_gray_mapping_0_0, 0), (self.lora_sdr_deinterleaver_0_0, 0))
        self.connect((self.lora_sdr_gray_mapping_0_1, 0), (self.lora_sdr_deinterleaver_0_1, 0))
        self.connect((self.lora_sdr_gray_mapping_0_1_0, 0), (self.lora_sdr_deinterleaver_0_1_0, 0))
        self.connect((self.lora_sdr_gray_mapping_0_1_0_0, 0), (self.lora_sdr_deinterleaver_0_1_0_0, 0))
        self.connect((self.lora_sdr_hamming_dec_0, 0), (self.lora_sdr_header_decoder_0, 0))
        self.connect((self.lora_sdr_hamming_dec_0_0, 0), (self.lora_sdr_header_decoder_0_0, 0))
        self.connect((self.lora_sdr_hamming_dec_0_1, 0), (self.lora_sdr_header_decoder_0_1, 0))
        self.connect((self.lora_sdr_hamming_dec_0_1_0, 0), (self.lora_sdr_header_decoder_0_1_0, 0))
        self.connect((self.lora_sdr_hamming_dec_0_1_0_0, 0), (self.lora_sdr_header_decoder_0_1_0_0, 0))
        self.connect((self.lora_sdr_header_decoder_0, 0), (self.lora_sdr_dewhitening_0, 0))
        self.connect((self.lora_sdr_header_decoder_0_0, 0), (self.lora_sdr_dewhitening_0_0, 0))
        self.connect((self.lora_sdr_header_decoder_0_1, 0), (self.lora_sdr_dewhitening_0_1, 0))
        self.connect((self.lora_sdr_header_decoder_0_1_0, 0), (self.lora_sdr_dewhitening_0_1_0, 0))
        self.connect((self.lora_sdr_header_decoder_0_1_0_0, 0), (self.lora_sdr_dewhitening_0_1_0_0, 0))
        self.connect((self.low_pass_filter_0, 0), (self.lora_sdr_frame_sync_0_0, 0))
        self.connect((self.low_pass_filter_0_0, 0), (self.lora_sdr_frame_sync_0_1, 0))
        self.connect((self.low_pass_filter_0_0_0, 0), (self.lora_sdr_frame_sync_0, 0))
        self.connect((self.low_pass_filter_0_0_1, 0), (self.lora_sdr_frame_sync_0_1_0, 0))
        self.connect((self.low_pass_filter_0_0_1_0, 0), (self.lora_sdr_frame_sync_0_1_0_0, 0))
        self.connect((self.uhd_usrp_source_0, 0), (self.blocks_file_sink_0, 0))
        self.connect((self.uhd_usrp_source_0, 0), (self.blocks_multiply_xx_0, 0))
        self.connect((self.uhd_usrp_source_0, 0), (self.blocks_multiply_xx_0_0, 0))
        self.connect((self.uhd_usrp_source_0, 0), (self.blocks_multiply_xx_0_0_0, 0))
        self.connect((self.uhd_usrp_source_0, 0), (self.blocks_multiply_xx_0_0_0_0, 0))
        self.connect((self.uhd_usrp_source_0, 0), (self.low_pass_filter_0_0_0, 0))
        self.connect((self.uhd_usrp_source_0, 0), (self.zeromq_pub_sink_0, 0))


    def get_soft_decoding(self):
        return self.soft_decoding

    def set_soft_decoding(self, soft_decoding):
        self.soft_decoding = soft_decoding

    def get_sf(self):
        return self.sf

    def set_sf(self, sf):
        self.sf = sf

    def get_samp_rate(self):
        return self.samp_rate

    def set_samp_rate(self, samp_rate):
        self.samp_rate = samp_rate
        self.analog_sig_source_x_0.set_sampling_freq(self.samp_rate)
        self.analog_sig_source_x_0_0.set_sampling_freq(self.samp_rate)
        self.analog_sig_source_x_0_1.set_sampling_freq(self.samp_rate)
        self.analog_sig_source_x_0_1_0.set_sampling_freq(self.samp_rate)
        self.low_pass_filter_0.set_taps(firdes.low_pass(1, self.samp_rate, 62500, 1000, window.WIN_HAMMING, 6.76))
        self.low_pass_filter_0_0.set_taps(firdes.low_pass(1, self.samp_rate, 62500, 1000, window.WIN_HAMMING, 6.76))
        self.low_pass_filter_0_0_0.set_taps(firdes.low_pass(1, self.samp_rate, 62500, 1000, window.WIN_HAMMING, 6.76))
        self.low_pass_filter_0_0_1.set_taps(firdes.low_pass(1, self.samp_rate, 62500, 1000, window.WIN_HAMMING, 6.76))
        self.low_pass_filter_0_0_1_0.set_taps(firdes.low_pass(1, self.samp_rate, 62500, 1000, window.WIN_HAMMING, 6.76))
        self.uhd_usrp_source_0.set_samp_rate(self.samp_rate)

    def get_pay_len(self):
        return self.pay_len

    def set_pay_len(self, pay_len):
        self.pay_len = pay_len

    def get_impl_head(self):
        return self.impl_head

    def set_impl_head(self, impl_head):
        self.impl_head = impl_head

    def get_has_crc(self):
        return self.has_crc

    def set_has_crc(self, has_crc):
        self.has_crc = has_crc

    def get_filename(self):
        return self.filename

    def set_filename(self, filename):
        self.filename = filename
        self.blocks_file_sink_0.open(self.filename)

    def get_cr(self):
        return self.cr

    def set_cr(self, cr):
        self.cr = cr

    def get_center_freq(self):
        return self.center_freq

    def set_center_freq(self, center_freq):
        self.center_freq = center_freq
        self.uhd_usrp_source_0.set_center_freq(self.center_freq, 0)

    def get_bw(self):
        return self.bw

    def set_bw(self, bw):
        self.bw = bw
        self.uhd_usrp_source_0.set_bandwidth(self.bw, 1)




def main(top_block_cls=lora_RX_4_headless, options=None):
    tb = top_block_cls()

    def sig_handler(sig=None, frame=None):
        tb.stop()
        tb.wait()

        sys.exit(0)

    signal.signal(signal.SIGINT, sig_handler)
    signal.signal(signal.SIGTERM, sig_handler)

    tb.start()
    tb.flowgraph_started.set()

    try:
        input('Press Enter to quit: ')
    except EOFError:
        pass
    tb.stop()
    tb.wait()


if __name__ == '__main__':
    main()
