"""Hand corrections for the Final Year bank, by source row number. No marked answer needed changing (see tools/build_y5.py for the checks)."""
# options that lost the letter in front of a hyphen when the source was made: row -> {broken: fixed}
O={117:{'arm':'D-arm'},934:{'penicillamine, with zinc as an alternative':'D-penicillamine, with zinc as an alternative'},1876:{'peptide level':'C-peptide level'},2409:{'reactive protein':'C-reactive protein'},2634:{'coli':'E. coli'}}
DIMER=(100,145,820,1421,1896,1901,2028,2569,4015)   # 'dimer ...' -> 'D-dimer ...'
# question text: row -> (old, new)
SUB={7887:('https://www.ncbi.nlm.nih.gov/pmc/articles/PMC4807322/ ',''),6606:('Handbook of Clinical Medicine p.456-58) ',''),
3954:('year-old male in a high-speed road accident,','A male in a high-speed road accident'),3997:('year-old with','A young patient with'),3998:('year-old with','A patient with')}
ESUB={2639:(' (Bailey & Love)','')}
# rows whose explanation ended with a pasted textbook list; the question's own explanation is complete without it
CUT=(8355,8367,8373,8383,8419,8651,8779,8784,8792,8798,8980,8981,8982)
# notes shown to students where sources differ
NOTE={1595:'Note: when the rectum is offered on its own, it is the commonest single site.',
1831:'Note: current NICE guidance gives a minimum of 8 appointments for uncomplicated dichorionic twins. 9 is the closest option here.',
8692:'Note: many current guidelines stop clopidogrel 5 to 7 days before surgery. Of the options here, this is the only accepted one.',
8919:'Note: ATLS (10th edition) now prefers the 4th or 5th intercostal space, just in front of the mid-axillary line, for needle decompression in adults. It is not offered here as a needle site.'}
# for the review list only: why a question is flagged
FLAG={3954:'The start of the question (the age) is missing in the supplied PDF. Completed without inventing an age.',3997:'The start of the question (the age) is missing in the supplied PDF. "Young" comes from its own explanation.',3998:'The start of the question (the age) is missing in the supplied PDF. Completed without inventing an age.',
1595:'Sources differ: another question gives the rectum as the commonest single site. Both are kept, with a note.',1831:'Marked answer (9) differs from current NICE guidance (8), and 8 is not an option. Kept, with a note.',8692:'Clopidogrel stop time differs between books (10 days here, 7 days in another question). Kept, with a note.',8919:'Older needle decompression site. Kept, with a note on the current ATLS site.',
380:'Mortality figures change with each national survey. Please confirm the figure your department teaches.',385:'Mortality figures change with each national survey. Please confirm the figure your department teaches.',2503:'Mortality figures change with each national survey. Please confirm the figure your department teaches.',5526:'Mortality figures change with each national survey. Please confirm the figure your department teaches.',
14:'Secondary postpartum haemorrhage: this question uses the older limit of 6 weeks, others use 12 weeks. Each explanation says so.'}
